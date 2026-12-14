"""Locating the external tools (Chromium browser and ffmpeg)."""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path

from .errors import ToolNotFound


def _which(name: str) -> str | None:
    p = shutil.which(name)
    return str(Path(p).resolve()) if p else None


def find_chrome(explicit: str | None = None) -> str:
    """Return a Chromium-based browser executable.

    Order: --chrome > HTMLMOTION_CHROME > well-known install locations > PATH.
    Chrome, Chromium and Edge are all acceptable because the exporter only uses
    standard DevTools Protocol commands.
    """
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("HTMLMOTION_CHROME")
    if env:
        candidates.append(env)
    system = platform.system()
    if system == "Windows":
        for base in [os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                     os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")]:
            if base:
                candidates += [
                    os.path.join(base, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(base, "Chromium", "Application", "chrome.exe"),
                    os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                ]
    elif system == "Darwin":
        candidates += [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ]
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "microsoft-edge-stable"):
            p = _which(name)
            if p:
                candidates.append(p)
    for c in candidates:
        try:
            if c and Path(c).expanduser().is_file():
                return str(Path(c).expanduser().resolve())
        except OSError:
            pass
    raise ToolNotFound(
        "找不到 Chrome / Chromium / Edge 浏览器。请安装 Chrome，或用 --chrome PATH 指定可执行文件，"
        "或设置环境变量 HTMLMOTION_CHROME。"
    )


def find_ffmpeg(explicit: str | None = None) -> str:
    """Order: --ffmpeg > HTMLMOTION_FFMPEG > PATH > a few common install folders."""
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("HTMLMOTION_FFMPEG")
    if env:
        candidates.append(env)
    for name in ("ffmpeg", "ffmpeg.exe"):
        p = _which(name)
        if p:
            candidates.append(p)
    if platform.system() == "Windows":
        for base in [os.environ.get("LOCALAPPDATA", ""), r"C:\ProgramData\chocolatey\bin", os.environ.get("USERPROFILE", "")]:
            if base:
                candidates += [
                    os.path.join(base, "Microsoft", "WinGet", "Links", "ffmpeg.exe"),
                    os.path.join(base, "ffmpeg", "bin", "ffmpeg.exe"),
                    os.path.join(base, "scoop", "shims", "ffmpeg.exe"),
                ]
    for c in candidates:
        try:
            if c and Path(c).expanduser().is_file():
                return str(Path(c).expanduser().resolve())
        except OSError:
            pass
    raise ToolNotFound(
        "找不到 ffmpeg。请安装 ffmpeg 并加入 PATH，或用 --ffmpeg PATH 指定，或设置环境变量 HTMLMOTION_FFMPEG。"
    )


def tool_version(path: str, args: list[str], timeout: float = 15.0) -> str:
    try:
        r = subprocess.run([path] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        text = (r.stdout or r.stderr or "").strip().splitlines()
        return text[0] if text else "(no version output)"
    except Exception as exc:
        return f"(version check failed: {exc})"
