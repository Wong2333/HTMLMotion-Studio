"""Deterministic HTML → video export.

The page provides a small contract:

    window.htmlmotion = {
      duration: number,              // seconds
      width?: number, height?: number, fps?: number,
      audio?: string,                // optional hint for preview/export
      renderAt(t) { ... },           // draw the frame for time t (seconds)
      setExportMode?(on) { ... }     // optional: pause preview UI/loops
    }

The exporter runs the page in headless Chrome, calls renderAt(t) for every
output frame, grabs full-page JPEG screenshots through CDP and pipes them into
ffmpeg together with the soundtrack. The page is never asked to "play in real
time", so capture speed cannot cause drift or dropped frames.
"""
from __future__ import annotations

import json
import math
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .cdp import CDP, CDPError
from .errors import ExportError, ProjectError, ToolNotFound
from .ffmpeg import X264_PRESETS, build_ffmpeg_command
from .jpegutil import jpeg_size
from .project import Project
from .server import LocalServer
from .tools import find_chrome, find_ffmpeg


@dataclass
class ExportResult:
    output: Path
    width: int
    height: int
    fps: int
    frames: int
    duration: float
    start: float
    audio: Path | None
    elapsed: float
    size_bytes: int


@dataclass
class _Browser:
    proc: subprocess.Popen
    cdp: CDP
    profile_dir: Path
    log_path: Path
    log_file: object


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _tail(path: Path, max_chars: int = 3000) -> str:
    try:
        data = path.read_bytes()[-max_chars:]
        return data.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def _http_json(url: str, timeout: float = 1.5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _find_page_ws(port: int) -> str:
    deadline = time.time() + 8
    last_err = None
    while time.time() < deadline:
        try:
            targets = _http_json(f"http://127.0.0.1:{port}/json/list")
            for t in targets:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    return t["webSocketDebuggerUrl"]
        except Exception as exc:
            last_err = exc
        time.sleep(0.1)
    raise ExportError("Chrome 已启动，但没有找到可控制的页面标签。" + (f"（{last_err}）" if last_err else ""))


def _launch_browser(chrome: str, tmp_dir: Path, extra_args: list[str] | None = None) -> _Browser:
    port = _free_port()
    profile = tmp_dir / "chrome-profile"
    log_path = tmp_dir / "chrome.log"
    args = [
        chrome, "--headless=new", "--hide-scrollbars", "--mute-audio",
        "--disable-extensions", "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--disable-component-update", "--disable-sync",
        "--disable-default-apps", "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
        "--autoplay-policy=no-user-gesture-required",
        "--remote-debugging-port=" + str(port), "--remote-allow-origins=*",
        "--user-data-dir=" + str(profile),
        "--window-size=1280,720", "--force-device-scale-factor=1",
        "--disable-features=Translate,OptimizationGuideModelDownloading,MediaRouter",
    ]
    if extra_args:
        args.extend(extra_args)
    args.append("about:blank")
    log_file = open(log_path, "wb")
    proc = subprocess.Popen(args, stdout=log_file, stderr=log_file, stdin=subprocess.DEVNULL)
    deadline = time.time() + 30
    version = None
    while time.time() < deadline:
        if proc.poll() is not None:
            log_file.flush()
            raise ExportError(
                "浏览器启动失败（退出码 %s）。Chrome 日志：\n%s" % (proc.returncode, _tail(log_path) or "(空)")
            )
        try:
            version = _http_json(f"http://127.0.0.1:{port}/json/version", timeout=1.0)
            if version:
                break
        except (urllib.error.URLError, ConnectionError, OSError, TimeoutError):
            pass
        time.sleep(0.15)
    if not version:
        try:
            proc.terminate(); proc.wait(timeout=3)
        except Exception:
            pass
        log_file.close()
        raise ExportError("等待浏览器 DevTools 端口超时。Chrome 日志：\n%s" % (_tail(log_path) or "(空)"))
    try:
        cdp = CDP(_find_page_ws(port), timeout=120.0)
    except Exception:
        try:
            proc.terminate(); proc.wait(timeout=3)
        except Exception:
            pass
        log_file.close()
        raise
    return _Browser(proc=proc, cdp=cdp, profile_dir=profile, log_path=log_path, log_file=log_file)


def _close_browser(b: _Browser | None) -> None:
    if not b:
        return
    try:
        b.cdp.close()
    except Exception:
        pass
    try:
        if b.proc.poll() is None:
            b.proc.terminate()
            try:
                b.proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                b.proc.kill()
                b.proc.wait(timeout=4)
    except Exception:
        pass
    try:
        b.log_file.close()
    except Exception:
        pass


def _set_viewport(cdp: CDP, width: int, height: int) -> None:
    cdp.call("Emulation.setDeviceMetricsOverride", {
        "width": int(width), "height": int(height), "deviceScaleFactor": 1,
        "mobile": False, "screenWidth": int(width), "screenHeight": int(height),
    })


def _wait_contract(cdp: CDP, timeout: float = 45.0) -> dict:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            info = cdp.evaluate(
                "(() => { const h = window.htmlmotion; return {"
                "ready: document.readyState,"
                "has: !!h,"
                "fn: !!h && typeof h.renderAt === 'function',"
                "title: document.title || '',"
                "href: location.href || ''}; })()"
            )
            last = info
            if info and info.get("ready") == "complete" and info.get("fn"):
                return info
        except CDPError as exc:
            last = str(exc)
        time.sleep(0.1)
    raise ExportError(
        "页面没有暴露 window.htmlmotion.renderAt(t)。请在入口 HTML 中加载 HTMLMotion 运行时，"
        "或按 docs/authoring.md 手动实现契约。\n页面状态：" + json.dumps(last, ensure_ascii=False)
    )


def _wait_ready_promise(cdp: CDP) -> None:
    try:
        cdp.evaluate(
            "(async () => { if (window.htmlmotion && window.htmlmotion.ready) await window.htmlmotion.ready;"
            " if (document.fonts && document.fonts.ready) await document.fonts.ready; return true; })()",
            await_promise=True,
        )
    except CDPError as exc:
        raise ExportError("页面初始化失败（htmlmotion.ready / 字体加载）：" + str(exc)) from exc


def _read_meta(cdp: CDP) -> dict:
    return cdp.evaluate(
        "(() => { const h = window.htmlmotion || {}; const n = v => (typeof v === 'number' && isFinite(v)) ? v : null;"
        " return { duration: n(h.duration), width: n(h.width), height: n(h.height), fps: n(h.fps),"
        " audio: typeof h.audio === 'string' ? h.audio : null, title: typeof h.title === 'string' ? h.title : null,"
        " artist: typeof h.artist === 'string' ? h.artist : null }; })()"
    ) or {}


def _navigate(cdp: CDP, url: str) -> None:
    try:
        res = cdp.call("Page.navigate", {"url": url})
    except CDPError as exc:
        raise ExportError("无法打开页面：" + str(exc)) from exc
    if res.get("errorText"):
        raise ExportError("无法打开页面：" + str(res["errorText"]))
    _wait_contract(cdp)
    _wait_ready_promise(cdp)


def _enter_export_mode(cdp: CDP) -> None:
    cdp.evaluate(
        "(() => {"
        " const st = document.createElement('style'); st.id = 'htmlmotion-export-css';"
        " st.textContent = 'html{scrollbar-width:none!important}::-webkit-scrollbar{display:none!important}';"
        " (document.head || document.documentElement).appendChild(st);"
        " if (window.htmlmotion && typeof window.htmlmotion.setExportMode === 'function') window.htmlmotion.setExportMode(true);"
        " return true; })()"
    )


def _resolve_audio(project: Project, meta: dict) -> Path | None:
    ov = project.overrides
    cfg = project.config
    if ov.get("audio") is not None:
        p = Path(ov["audio"]).expanduser()
        if not p.is_absolute():
            p = (Path.cwd() / p).resolve()
        if not p.is_file():
            raise ProjectError(f"找不到音频文件：{p}")
        return p.resolve()
    if ov.get("silent") is True or cfg.get("silent") is True:
        return None
    if "audio" in cfg:
        v = cfg["audio"]
        if v is None or v is False or v == "":
            return None
        p = Path(str(v)).expanduser()
        if not p.is_absolute():
            p = (project.root / p).resolve()
        if not p.is_file():
            raise ProjectError(f"找不到项目配置里的音频文件：{p}")
        return p.resolve()
    if meta.get("audio"):
        rel = str(meta["audio"])
        if "://" in rel:
            raise ProjectError("htmlmotion.audio 必须是本地文件路径，不能是网络 URL：" + rel)
        p = Path(rel)
        if rel.startswith("/"):
            p = (project.root / rel.lstrip("/")).resolve()
        elif not p.is_absolute():
            p = (project.entry_path.parent / p).resolve()
        if not p.is_file():
            raise ProjectError(f"找不到页面 htmlmotion.audio 指向的音频文件：{p}")
        return p
    return None


def _resolve_output(project: Project) -> Path:
    v = project.value("output")
    if v is None:
        p = project.root / "dist" / (Path(project.entry).stem + ".mp4")
    else:
        p = Path(str(v)).expanduser()
        if not p.is_absolute():
            p = (project.root / p).resolve()
    if p.suffix == "":
        p = p.with_suffix(".mp4")
    if p.suffix.lower() != ".mp4":
        raise ProjectError("输出文件必须是 .mp4：" + str(p))
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.is_dir():
        raise ProjectError("输出路径是一个目录：" + str(p))
    return p.resolve()


def _as_int(project: Project, key: str, meta: dict, default: int, lo: int, hi: int) -> int:
    v = project.value(key)
    if v is None:
        v = meta.get(key)
    if v is None:
        v = default
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ProjectError(f"{key} 必须是整数")
    if not (lo <= n <= hi):
        raise ProjectError(f"{key} 必须在 {lo}..{hi} 之间（当前 {n}）")
    return n


def _as_float(project: Project, key: str, default: float, lo: float, hi: float) -> float:
    v = project.value(key, default)
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise ProjectError(f"{key} 必须是数字")
    if not math.isfinite(n) or not (lo <= n <= hi):
        raise ProjectError(f"{key} 必须在 {lo}..{hi} 之间（当前 {n}）")
    return n


def export_project(
    project: Project,
    *,
    chrome: str | None = None,
    ffmpeg: str | None = None,
    chrome_args: list[str] | None = None,
    keep_partial: bool = False,
    log=print,
) -> ExportResult:
    """Render *project* and encode an MP4. Returns an ExportResult."""
    t_all = time.time()
    entry = project.entry_path
    if not entry.is_file():
        raise ProjectError(f"入口 HTML 不存在：{entry}")
    chrome_path = find_chrome(chrome)
    ffmpeg_path = find_ffmpeg(ffmpeg)

    tmp = Path(tempfile.mkdtemp(prefix="htmlmotion-"))
    server: LocalServer | None = None
    browser: _Browser | None = None
    ff_proc = None
    ff_log_file = None
    ff_log_path = tmp / "ffmpeg.log"
    output: Path | None = None
    ff_started = False
    succeeded = False
    try:
        server = LocalServer(project.root, port=0, quiet=True).start()
        url = server.url_for(project.entry)
        browser = _launch_browser(chrome_path, tmp, chrome_args)
        cdp = browser.cdp
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")

        # First pass: read the contract's metadata at a neutral viewport.
        _set_viewport(cdp, 1280, 720)
        _navigate(cdp, url)
        meta0 = _read_meta(cdp)

        width = _as_int(project, "width", meta0, 1920, 16, 7680)
        height = _as_int(project, "height", meta0, 1080, 16, 7680)
        fps = _as_int(project, "fps", meta0, 30, 1, 120)
        if width % 2 or height % 2:
            raise ProjectError("width 和 height 必须是偶数，才能编码为 H.264 yuv420p")
        dur_v = project.value("duration")
        if dur_v is None:
            dur_v = meta0.get("duration")
        if dur_v is None:
            raise ProjectError("无法确定时长：请在 htmlmotion.project.json 或命令行给出 duration，或在页面里设置 htmlmotion.duration")
        try:
            page_duration = float(dur_v)
        except (TypeError, ValueError):
            raise ProjectError("duration 必须是数字")
        if not math.isfinite(page_duration) or page_duration <= 0:
            raise ProjectError("duration 必须大于 0 秒")
        start = _as_float(project, "start", 0.0, 0.0, 1e9)
        end_v = project.value("end")
        end = float(end_v) if end_v is not None else page_duration
        if not math.isfinite(end) or end <= 0:
            raise ProjectError("end 必须大于 0 秒")
        if end > page_duration:
            log(f"  [warn] end={end:.3f}s 超过时长，已截断到 {page_duration:.3f}s")
            end = page_duration
        if start >= end:
            raise ProjectError(f"时间范围无效：start={start:.3f}s, end={end:.3f}s")
        crf = _as_float(project, "crf", 18.0, 0.0, 51.0)
        quality = _as_int(project, "quality", {}, 92, 1, 100)
        preset = str(project.value("preset", "medium"))
        if preset not in X264_PRESETS:
            raise ProjectError("preset 必须是以下之一：" + ", ".join(X264_PRESETS))
        audio = _resolve_audio(project, meta0)
        output = _resolve_output(project)
        title = project.title or meta0.get("title") or project.name
        artist = project.artist or meta0.get("artist") or None
        frame_count = max(1, math.ceil((end - start) * fps - 1e-9))
        duration = frame_count / fps

        # Final viewport + reload, so layout is computed at the export size.
        _set_viewport(cdp, width, height)
        _navigate(cdp, url)
        _enter_export_mode(cdp)

        log("")
        log(f"  Project   {project.name}")
        log(f"  Entry     {entry}")
        log(f"  Output    {output}")
        log(f"  Format    {width}x{height} @ {fps} fps | {frame_count} frames")
        log(f"  Range     {start:.2f}s -> {end:.2f}s  ({duration:.2f}s)")
        log(f"  Audio     {audio if audio else '(silent)'}")
        log(f"  Chrome    {chrome_path}")
        log(f"  ffmpeg    {ffmpeg_path}")
        log("")

        ff_cmd = build_ffmpeg_command(
            ffmpeg_path, output, fps=fps, duration=duration, audio_path=audio, audio_start=start,
            crf=crf, preset=preset, title=title, artist=artist,
            comment="Rendered offline with HTMLMotion Studio.",
        )
        ff_log_file = open(ff_log_path, "wb")
        ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=ff_log_file, stderr=ff_log_file, bufsize=0)
        ff_started = True

        log(f"  [render] {frame_count} frames, deterministic ticks, headless Chromium -> ffmpeg")
        last_log = time.time()
        for i in range(frame_count):
            t = start + i / fps
            js = (
                "(async () => { const h = window.htmlmotion;"
                f" const r = h.renderAt({t!r});"
                " if (r && typeof r.then === 'function') await r;"
                " await new Promise(res => requestAnimationFrame(() => requestAnimationFrame(res)));"
                " return true; })()"
            )
            cdp.evaluate(js, await_promise=True)
            jpg = cdp.screenshot_jpeg(quality)
            if i == 0:
                dim = jpeg_size(jpg)
                if dim != (width, height):
                    raise ExportError(
                        f"截图尺寸 {dim} 与目标 {width}x{height} 不一致。"
                        "请确认页面在无滚动条情况下铺满视口，并检查 devicePixelRatio / CSS 缩放。"
                    )
            if ff_proc.poll() is not None:
                raise ExportError("ffmpeg 提前退出（code=%s）。日志：\n%s" % (ff_proc.returncode, _tail(ff_log_path)))
            try:
                ff_proc.stdin.write(jpg)
                ff_proc.stdin.flush()
            except Exception as exc:
                raise ExportError("写入 ffmpeg 失败：" + repr(exc)) from exc
            now = time.time()
            if i == 0 or (i + 1) % 150 == 0 or (now - last_log) > 20:
                elapsed = now - t_all
                rate = (i + 1) / max(1e-6, elapsed)
                eta = (frame_count - i - 1) / max(1e-6, rate)
                log(f"  [render] {i + 1}/{frame_count}  {rate:.2f} fps  elapsed {elapsed:.0f}s  eta {eta:.0f}s")
                last_log = now

        try:
            ff_proc.stdin.close()
        except Exception:
            pass
        log("  [encode] frames done, waiting for encoder to finish...")
        try:
            rc = ff_proc.wait(timeout=1800)
        except subprocess.TimeoutExpired:
            ff_proc.kill()
            raise ExportError("ffmpeg 编码超时")
        if rc != 0:
            raise ExportError("ffmpeg 失败（code=%s）。日志：\n%s" % (rc, _tail(ff_log_path)))
        if not output.is_file() or output.stat().st_size == 0:
            raise ExportError("ffmpeg 没有生成输出文件：" + str(output))
        result = ExportResult(
            output=output, width=width, height=height, fps=fps, frames=frame_count,
            duration=frame_count / fps, start=start, audio=audio, elapsed=time.time() - t_all,
            size_bytes=output.stat().st_size,
        )
        log("")
        log(f"  Done      {output}")
        log(f"            {result.size_bytes / 1024 / 1024:.2f} MB  |  {result.duration:.2f}s  |  {frame_count} frames  |  {result.elapsed:.1f}s")
        succeeded = True
        return result
    except ToolNotFound:
        raise
    except ExportError:
        raise
    except CDPError as exc:
        extra = ""
        if browser:
            t = _tail(browser.log_path)
            if t:
                extra = "\nChrome 日志：\n" + t
        raise ExportError("浏览器/页面通信失败：" + str(exc) + extra) from exc
    except Exception:
        if ff_started and ff_proc is not None and ff_proc.poll() is None:
            try:
                ff_proc.stdin.close()
            except Exception:
                pass
        raise
    finally:
        if ff_started and ff_proc is not None:
            try:
                if ff_proc.poll() is None:
                    ff_proc.kill()
            except Exception:
                pass
            try:
                if ff_proc.stdin:
                    ff_proc.stdin.close()
            except Exception:
                pass
        if ff_log_file:
            try:
                ff_log_file.close()
            except Exception:
                pass
        _close_browser(browser)
        if server:
            try:
                server.close()
            except Exception:
                pass
        try:
            if not keep_partial and not succeeded and ff_started and output is not None and output.exists():
                output.unlink()
        except Exception:
            pass
        try:
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass
