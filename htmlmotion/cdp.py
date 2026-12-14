"""A tiny stdlib-only Chrome DevTools Protocol client.

Only the handful of commands the exporter needs are wrapped. No third-party
packages and no network access beyond the local DevTools socket are required.
"""
from __future__ import annotations

import base64
import json
import os
import socket
import struct
import urllib.parse

__all__ = ["CDPError", "WebSocket", "CDP"]


class CDPError(RuntimeError):
    pass


class WebSocket:
    def __init__(self, url: str, timeout: float = 120.0):
        u = urllib.parse.urlparse(url)
        if u.scheme != "ws":
            raise CDPError(f"unsupported WebSocket URL: {url}")
        self.host = u.hostname or "127.0.0.1"
        self.port = u.port or 80
        self.path = u.path + (("?" + u.query) if u.query else "")
        self.sock = socket.create_connection((self.host, self.port), timeout=15.0)
        self.sock.settimeout(timeout)
        self._buf = bytearray()
        self._frag = bytearray()
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise CDPError("DevTools closed the WebSocket during the handshake")
            data += chunk
        head, rest = data.split(b"\r\n\r\n", 1)
        status = head.split(b"\r\n", 1)[0]
        if b" 101 " not in status:
            raise CDPError("WebSocket handshake failed: " + status.decode("latin-1", "replace"))
        self._buf = bytearray(rest)

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self._buf)))
            if not chunk:
                raise CDPError("DevTools connection closed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes = b"") -> None:
        mask = os.urandom(4)
        n = len(payload)
        header = bytearray([0x80 | opcode])
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack(">H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack(">Q", n))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def send(self, text: str) -> None:
        self._send_frame(0x1, text.encode("utf-8"))

    def recv(self) -> str:
        while True:
            b1, b2 = self._read_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read_exact(8))[0]
            if length > 512 * 1024 * 1024:
                raise CDPError("DevTools message too large")
            mask = self._read_exact(4) if masked else None
            payload = self._read_exact(length)
            if mask:
                payload = bytes(c ^ mask[i % 4] for i, c in enumerate(payload))
            if opcode == 0x9:       # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:       # pong
                continue
            if opcode == 0x8:       # close
                raise CDPError("DevTools closed the WebSocket")
            if opcode == 0x1:
                self._frag = bytearray(payload)
            elif opcode == 0x0:
                self._frag.extend(payload)
            else:
                continue
            if fin:
                return self._frag.decode("utf-8", "replace")

    def close(self) -> None:
        try:
            self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


class CDP:
    """One CDP page session."""

    def __init__(self, ws_url: str, timeout: float = 120.0):
        self.ws = WebSocket(ws_url, timeout=timeout)
        self._id = 0

    def call(self, method: str, params: dict | None = None, timeout: float | None = None):
        self._id += 1
        my_id = self._id
        if timeout is not None:
            self.ws.sock.settimeout(timeout)
        self.ws.send(json.dumps({"id": my_id, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") != my_id:
                continue  # events are not needed by the exporter
            if "error" in msg:
                err = msg["error"]
                raise CDPError(f"{method}: {err.get('message', err)}")
            return msg.get("result", {})

    def evaluate(self, expression: str, await_promise: bool = False, user_gesture: bool = False):
        res = self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": bool(await_promise),
                "userGesture": bool(user_gesture),
            },
        )
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            detail = d.get("exception", {}).get("description") or d.get("text") or "JavaScript exception"
            raise CDPError("Page JavaScript error: " + str(detail))
        return res.get("result", {}).get("value")

    def screenshot_jpeg(self, quality: int = 92) -> bytes:
        res = self.call(
            "Page.captureScreenshot",
            {
                "format": "jpeg",
                "quality": int(quality),
                "fromSurface": True,
                "captureBeyondViewport": False,
            },
            timeout=180.0,
        )
        try:
            return base64.b64decode(res["data"])
        except Exception as exc:
            raise CDPError(f"screenshot decode failed: {exc}") from exc

    def close(self) -> None:
        self.ws.close()
