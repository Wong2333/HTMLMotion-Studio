"""Local static file server with byte-range support for preview and export."""
from __future__ import annotations

import mimetypes
import os
import re
import threading
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_EXTRA_TYPES = {
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".svg": "image/svg+xml",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".wasm": "application/wasm",
}


class StaticHandler(SimpleHTTPRequestHandler):
    """SimpleHTTPRequestHandler with Range support (needed to seek audio)."""

    server_version = "HTMLMotionStatic/1.0"
    quiet = True

    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=directory, **kwargs)

    def log_message(self, fmt, *args):
        if not self.quiet:
            super().log_message(fmt, *args)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def guess_type(self, path):
        ext = os.path.splitext(str(path))[1].lower()
        if ext in _EXTRA_TYPES:
            return _EXTRA_TYPES[ext]
        return super().guess_type(path)

    def do_GET(self):
        if not self._serve_range(head=False):
            super().do_GET()

    def do_HEAD(self):
        if not self._serve_range(head=True):
            super().do_HEAD()

    def _serve_range(self, head: bool) -> bool:
        rng = self.headers.get("Range")
        if not rng:
            return False
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
        if not m:
            return False
        raw_path = self.translate_path(self.path)
        if not os.path.isfile(raw_path):
            return False
        size = os.path.getsize(raw_path)
        a, b = m.group(1), m.group(2)
        try:
            if a == "":
                if b == "":
                    return False
                suffix = int(b)
                if suffix <= 0:
                    self.send_error(416, "Range Not Satisfiable")
                    return True
                start = max(0, size - suffix)
                end = size - 1
            else:
                start = int(a)
                end = int(b) if b else size - 1
                if start >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return True
                end = min(end, size - 1)
                if end < start:
                    return False
        except ValueError:
            return False
        length = end - start + 1
        ctype = self.guess_type(raw_path) or "application/octet-stream"
        self.send_response(206)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(length))
        self.end_headers()
        if not head:
            try:
                with open(raw_path, "rb") as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk = f.read(min(65536, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
        return True


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        exc = __import__("sys").exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


class LocalServer:
    """A background static server rooted at *directory*."""

    def __init__(self, directory: str | os.PathLike, port: int = 0, quiet: bool = True):
        self.directory = Path(directory).resolve()
        if not self.directory.is_dir():
            raise FileNotFoundError(str(self.directory))

        class Handler(StaticHandler):
            pass
        Handler.quiet = quiet

        def factory(*args, **kwargs):
            return Handler(*args, directory=str(self.directory), **kwargs)

        self.httpd = Server(("127.0.0.1", int(port)), factory)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, name="htmlmotion-static", daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def url_for(self, relative_path: str) -> str:
        rel = relative_path.replace("\\", "/").lstrip("/")
        return self.base_url + "/" + urllib.parse.quote(rel, safe="/:@!$&'()*+,;=-._~")

    def start(self) -> "LocalServer":
        self.thread.start()
        return self

    def close(self) -> None:
        try:
            self.httpd.shutdown()
        finally:
            self.httpd.server_close()
