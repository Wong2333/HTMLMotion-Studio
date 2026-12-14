"""Command line interface for HTMLMotion Studio."""
from __future__ import annotations

import argparse
import os
import platform
import sys
import time
import traceback
import webbrowser
from pathlib import Path

from . import __version__
from .errors import ExportError, HTMLMotionError, ProjectError, ToolNotFound
from .exporter import export_project
from .ffmpeg import X264_PRESETS
from .project import init_project, load_project
from .server import LocalServer
from .tools import find_chrome, find_ffmpeg, tool_version


def _e(err) -> None:
    print("Error:", err, file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="htmlmotion",
        description="HTMLMotion Studio — 用 HTML 做动画，离线导出 MP4 视频",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  htmlmotion init my-film\n"
            "  htmlmotion preview my-film\n"
            "  htmlmotion export my-film\n"
            "  htmlmotion export my-film --start 0 --end 5 --out preview.mp4\n"
            "  htmlmotion doctor\n"
        ),
    )
    p.add_argument("--version", action="version", version="HTMLMotion Studio " + __version__)
    sub = p.add_subparsers(dest="command", required=True)

    pi = sub.add_parser("init", help="用 ORBIT 示例模板新建一个动画项目")
    pi.add_argument("dir", help="目标目录")
    pi.add_argument("--force", action="store_true", help="目标目录不为空时也继续")

    pp = sub.add_parser("preview", help="启动本地服务器并在浏览器中预览")
    pp.add_argument("target", help="项目目录、htmlmotion.project.json 或 HTML 文件")
    pp.add_argument("--port", type=int, default=4173, help="端口，默认 4173；0 表示自动选择")
    pp.add_argument("--no-open", action="store_true", help="只打印地址，不自动打开浏览器")

    pd = sub.add_parser("doctor", help="检查 Python、Chrome/Chromium 和 ffmpeg")
    pd.add_argument("--chrome", help="浏览器可执行文件路径")
    pd.add_argument("--ffmpeg", help="ffmpeg 可执行文件路径")

    pe = sub.add_parser("export", help="逐帧渲染并导出 MP4")
    pe.add_argument("target", help="项目目录、htmlmotion.project.json 或 HTML 文件")
    pe.add_argument("--out", help="输出 MP4 路径（相对当前目录；默认用项目配置）")
    g = pe.add_mutually_exclusive_group()
    g.add_argument("--audio", help="音轨文件路径（相对当前目录）")
    g.add_argument("--silent", action="store_true", default=None, help="不合成音轨")
    pe.add_argument("--width", type=int, help="输出宽度（偶数）")
    pe.add_argument("--height", type=int, help="输出高度（偶数）")
    pe.add_argument("--fps", type=int, help="帧率")
    pe.add_argument("--duration", type=float, help="动画时长（秒），覆盖页面/项目里的时长")
    pe.add_argument("--start", type=float, help="从哪里开始（秒）")
    pe.add_argument("--end", type=float, help="到哪里结束（秒）")
    pe.add_argument("--crf", type=float, help="x264 CRF，默认 18（越小越清晰）")
    pe.add_argument("--preset", choices=X264_PRESETS, help="x264 preset，默认 medium")
    pe.add_argument("--quality", type=int, help="中间 JPEG 质量 1-100，默认 92")
    pe.add_argument("--chrome", help="Chrome/Chromium/Edge 可执行文件")
    pe.add_argument("--ffmpeg", help="ffmpeg 可执行文件")
    pe.add_argument("--chrome-arg", action="append", default=[], help="追加给浏览器的参数（可重复）")
    pe.add_argument("--keep-partial", action="store_true", help="失败时保留已经写入的输出文件")
    return p


def cmd_init(args) -> int:
    try:
        tgt, cfg = init_project(args.dir, force=args.force)
    except HTMLMotionError as exc:
        _e(exc)
        return 1
    print("Created project:", tgt)
    print()
    files = sorted(p.name + ("/" if p.is_dir() else "") for p in tgt.iterdir())
    print("  " + "  ".join(files))
    print()
    print("Next steps:")
    print("  cd", tgt)
    print("  htmlmotion preview .")
    print("  htmlmotion export .")
    print()
    print("If htmlmotion is not on PATH, run it from the repository, e.g.:")
    print("  python <repo>/bin/htmlmotion preview .")
    return 0


def cmd_preview(args) -> int:
    try:
        project = load_project(args.target)
    except HTMLMotionError as exc:
        _e(exc)
        return 1
    server = None
    port0 = max(0, int(args.port))
    ports = [0] if port0 == 0 else range(port0, port0 + 25)
    last_err = None
    for p in ports:
        try:
            server = LocalServer(project.root, port=p, quiet=False).start()
            break
        except OSError as exc:
            last_err = exc
    if server is None:
        _e(f"端口 {args.port} 附近没有可用端口：{last_err}")
        return 1
    url = server.url_for(project.entry)
    print("Preview:", url)
    print("Root:   ", project.root)
    print("Press Ctrl+C to stop.")
    if not args.no_open:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        while True:
            time.sleep(0.4)
    except KeyboardInterrupt:
        print()
    finally:
        server.close()
    return 0


def cmd_doctor(args) -> int:
    print("HTMLMotion Studio", __version__)
    print("Python  ", sys.version.split()[0], "on", platform.platform())
    ok = True
    try:
        chrome = find_chrome(args.chrome)
        print("Browser ", chrome)
        print("        ", tool_version(chrome, ["--version"]))
    except ToolNotFound as exc:
        ok = False
        print("Browser  NOT FOUND")
        print("        ", exc)
    try:
        ffmpeg = find_ffmpeg(args.ffmpeg)
        print("ffmpeg  ", ffmpeg)
        print("        ", tool_version(ffmpeg, ["-version"]))
    except ToolNotFound as exc:
        ok = False
        print("ffmpeg   NOT FOUND")
        print("        ", exc)
    print()
    print("Tips:")
    print("  set HTMLMOTION_CHROME=C:\\path\\to\\chrome.exe")
    print("  set HTMLMOTION_FFMPEG=C:\\path\\to\\ffmpeg.exe")
    print("  or pass --chrome / --ffmpeg to `htmlmotion export`.")
    return 0 if ok else 1


def _apply_export_overrides(project, args) -> None:
    ov = project.overrides
    if args.out:
        ov["output"] = str(Path(args.out).expanduser().resolve())
    if args.audio:
        ov["audio"] = str(Path(args.audio).expanduser().resolve())
    if args.silent is True:
        ov["silent"] = True
    for key in ("width", "height", "fps", "duration", "start", "end", "crf", "preset", "quality"):
        val = getattr(args, key, None)
        if val is not None:
            ov[key] = val


def cmd_export(args) -> int:
    try:
        project = load_project(args.target)
        _apply_export_overrides(project, args)
        result = export_project(
            project,
            chrome=args.chrome,
            ffmpeg=args.ffmpeg,
            chrome_args=list(args.chrome_arg or []),
            keep_partial=bool(args.keep_partial),
        )
        print()
        print("Video ready:", result.output)
        return 0
    except ToolNotFound as exc:
        _e(exc)
        return 2
    except (ProjectError, ExportError) as exc:
        _e(exc)
        return 1
    except KeyboardInterrupt:
        print("\nAborted.", file=sys.stderr)
        return 130
    except Exception as exc:
        if os.environ.get("HTMLMOTION_DEBUG"):
            traceback.print_exc()
        _e(exc)
        print("(set HTMLMOTION_DEBUG=1 for a full traceback)", file=sys.stderr)
        return 1


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "init":
        return cmd_init(args)
    if args.command == "preview":
        return cmd_preview(args)
    if args.command == "doctor":
        return cmd_doctor(args)
    if args.command == "export":
        return cmd_export(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
