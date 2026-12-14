"""Fast, browser-free unit tests for HTMLMotion Studio."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import urllib.request
import uuid
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from htmlmotion.errors import ProjectError
from htmlmotion.exporter import _resolve_audio, _resolve_output
from htmlmotion.ffmpeg import build_ffmpeg_command
from htmlmotion.jpegutil import jpeg_size
from htmlmotion.project import Project, init_project, load_project
from htmlmotion.server import LocalServer


@contextmanager
def temp_dir():
    """A temporary directory inside the repo.

    (Using our own folder keeps tests working in sandboxes whose %TEMP% folder
    rejects child directories; it behaves like tempfile.TemporaryDirectory.)
    """
    base = ROOT / ".test-tmp"
    base.mkdir(exist_ok=True)
    d = base / (str(os.getpid()) + "-" + uuid.uuid4().hex[:8])
    d.mkdir()
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


class JpegTests(unittest.TestCase):
    def test_jpeg_dimensions(self):
        # SOI, a tiny APP0, SOF0 (height 0x0438 = 1080, width 0x0780 = 1920), then padding.
        data = bytes.fromhex(
            "ffd8 ffe000040000 ffc00011 08 0438 0780 03 011100 021101 031101"
        )
        self.assertEqual(jpeg_size(data), (1920, 1080))

    def test_not_jpeg(self):
        self.assertIsNone(jpeg_size(b"not a jpeg"))
        self.assertIsNone(jpeg_size(b""))


class FfmpegTests(unittest.TestCase):
    def test_silent_command(self):
        cmd = build_ffmpeg_command("ffmpeg", "out.mp4", fps=30, duration=3.5, audio_path=None, crf=18, preset="medium", title="t")
        self.assertIn("image2pipe", cmd)
        self.assertIn("-an", cmd)
        self.assertNotIn("1:a:0", cmd)
        self.assertIn("-t", cmd)
        self.assertEqual(cmd[cmd.index("-t") + 1], "3.500000")
        self.assertEqual(cmd[-1], "out.mp4")

    def test_audio_command_with_clip_start(self):
        cmd = build_ffmpeg_command("ffmpeg", "out.mp4", fps=24, duration=2.0, audio_path="song.mp3", audio_start=5.0, crf=20, preset="fast")
        self.assertIn("song.mp3", cmd)
        self.assertNotIn("-an", cmd)
        self.assertEqual(cmd[cmd.index("-ss") + 1], "5.000000")
        self.assertEqual(cmd[cmd.index("-r") + 1], "24")
        self.assertIn("-map", cmd)
        self.assertEqual(cmd[cmd.index("-map") + 1], "0:v:0")
        self.assertEqual(cmd[cmd.index("-map") + 3], "1:a:0")


class ServerTests(unittest.TestCase):
    def test_range_request(self):
        with temp_dir() as td:
            root = Path(td)
            (root / "blob.bin").write_bytes(b"0123456789")
            server = LocalServer(root, port=0, quiet=True).start()
            try:
                url = server.base_url + "/blob.bin"
                full = urllib.request.urlopen(url, timeout=5).read()
                self.assertEqual(full, b"0123456789")
                req = urllib.request.Request(url, headers={"Range": "bytes=2-5"})
                with urllib.request.urlopen(req, timeout=5) as r:
                    self.assertEqual(r.status, 206)
                    self.assertEqual(r.headers.get("Content-Range"), "bytes 2-5/10")
                    self.assertEqual(r.headers.get("Accept-Ranges"), "bytes")
                    self.assertEqual(r.headers.get("Content-Length"), "4")
                    self.assertEqual(r.read(), b"2345")
                req = urllib.request.Request(url, headers={"Range": "bytes=-3"})
                with urllib.request.urlopen(req, timeout=5) as r:
                    self.assertEqual(r.status, 206)
                    self.assertEqual(r.read(), b"789")
            finally:
                server.close()


class ProjectTests(unittest.TestCase):
    def test_load_project_and_paths(self):
        with temp_dir() as td:
            root = Path(td)
            (root / "music").mkdir()
            (root / "music" / "a.wav").write_bytes(b"RIFF....WAVE")
            (root / "index.html").write_text("<!doctype html><title>t</title>", encoding="utf-8")
            cfg = {
                "name": "demo", "entry": "index.html", "width": 1280, "height": 720, "fps": 24,
                "duration": 12.5, "audio": "music/a.wav", "output": "out/x.mp4", "crf": 19,
            }
            (root / "htmlmotion.project.json").write_text(json.dumps(cfg), encoding="utf-8")
            p = load_project(root)
            self.assertEqual(p.name, "demo")
            self.assertEqual(p.entry, "index.html")
            self.assertEqual(p.value("width"), 1280)
            self.assertEqual(p.value("fps"), 24)
            self.assertEqual(_resolve_output(p), (root / "out" / "x.mp4").resolve())
            self.assertEqual(_resolve_audio(p, {}), (root / "music" / "a.wav").resolve())
            p.overrides.update({"width": 1920, "start": 1.25})
            self.assertEqual(p.value("width"), 1920)
            self.assertEqual(p.value("start"), 1.25)

    def test_metadata_audio_is_used_when_config_has_none(self):
        with temp_dir() as td:
            root = Path(td)
            (root / "assets").mkdir()
            (root / "assets" / "page.mp3").write_bytes(b"ID3")
            (root / "index.html").write_text("<!doctype html>", encoding="utf-8")
            p = Project(root=root, entry="index.html", config={"duration": 4})
            self.assertEqual(_resolve_audio(p, {"audio": "assets/page.mp3"}), (root / "assets" / "page.mp3").resolve())
            p2 = Project(root=root, entry="index.html", config={"audio": None})
            self.assertIsNone(_resolve_audio(p2, {"audio": "assets/page.mp3"}))

    def test_unknown_duration_config_does_not_block_load(self):
        with temp_dir() as td:
            root = Path(td)
            (root / "index.html").write_text("<!doctype html>", encoding="utf-8")
            p = load_project(root / "index.html")
            self.assertEqual(p.entry, "index.html")
            self.assertEqual(p.root, root.resolve())

    def test_bad_entry_is_reported(self):
        with temp_dir() as td:
            root = Path(td)
            (root / "htmlmotion.project.json").write_text(json.dumps({"entry": "missing.html"}), encoding="utf-8")
            with self.assertRaises(ProjectError):
                load_project(root)


class InitAndAssetsTests(unittest.TestCase):
    def test_runtime_copy_matches_example(self):
        a = (ROOT / "runtime" / "htmlmotion.js").read_bytes()
        b = (ROOT / "examples" / "orbit-demo" / "htmlmotion.js").read_bytes()
        self.assertEqual(a, b, "examples/orbit-demo/htmlmotion.js is stale; copy runtime/htmlmotion.js there")

    def test_init_project(self):
        with temp_dir() as td:
            target = Path(td) / "my-film"
            tgt, cfg = init_project(target)
            self.assertEqual(tgt, target.resolve())
            self.assertTrue((target / "index.html").is_file())
            self.assertTrue((target / "animation.js").is_file())
            self.assertTrue((target / "htmlmotion.js").is_file())
            self.assertTrue((target / "audio" / "score.mp3").is_file())
            self.assertEqual((target / "htmlmotion.js").read_bytes(), (ROOT / "runtime" / "htmlmotion.js").read_bytes())
            self.assertEqual(cfg["name"], "my-film")
            self.assertEqual(cfg["output"], "dist/my-film.mp4")
            saved = json.loads((target / "htmlmotion.project.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["output"], "dist/my-film.mp4")
            index = (target / "index.html").read_text(encoding="utf-8")
            self.assertIn("htmlmotion.js", index)
            self.assertNotIn("../../runtime/htmlmotion.js", index)
            # A second init into a non-empty directory refuses without --force.
            with self.assertRaises(ProjectError):
                init_project(target)

    def test_examples_expose_window_contract(self):
        dom = (ROOT / "examples" / "dom-poster" / "index.html").read_text(encoding="utf-8")
        self.assertIn("window.htmlmotion", dom)
        self.assertIn("renderAt", dom)
        self.assertIn("setExportMode", dom)
        self.assertIn("DOM POSTER", dom)
        orbit = (ROOT / "examples" / "orbit-demo" / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="htmlmotion.js"', orbit)
        self.assertIn('src="animation.js"', orbit)
        anim = (ROOT / "examples" / "orbit-demo" / "animation.js").read_text(encoding="utf-8")
        self.assertIn("HTMLMotion.create", anim)
        self.assertIn("render(ctx, t", anim)

    def test_dom_poster_inline_script_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        html = (ROOT / "examples" / "dom-poster" / "index.html").read_text(encoding="utf-8")
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S)
        self.assertTrue(scripts, "no inline script found")
        with temp_dir() as td:
            js = td / "dom-inline.js"
            js.write_text("\n".join(scripts), encoding="utf-8")
            r = subprocess.run([node, "--check", str(js)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
