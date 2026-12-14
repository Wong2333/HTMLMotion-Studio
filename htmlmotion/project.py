"""Project loading, configuration, and the `init` scaffold."""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ProjectError

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_NAME = "htmlmotion.project.json"
TEMPLATE_DIR = REPO_ROOT / "examples" / "orbit-demo"
RUNTIME_FILE = REPO_ROOT / "runtime" / "htmlmotion.js"


@dataclass
class Project:
    root: Path
    entry: str
    config: dict = field(default_factory=dict)
    overrides: dict = field(default_factory=dict)

    @property
    def entry_path(self) -> Path:
        p = Path(self.entry)
        if p.is_absolute():
            return p
        return (self.root / p).resolve()

    def value(self, key: str, default=None):
        if key in self.overrides and self.overrides[key] is not None:
            return self.overrides[key]
        if key in self.config and self.config[key] is not None:
            return self.config[key]
        return default

    def has_config_key(self, key: str) -> bool:
        return key in self.config

    @property
    def name(self) -> str:
        return str(self.value("name", Path(self.entry).stem))

    @property
    def title(self) -> str | None:
        return self.value("title")

    @property
    def artist(self) -> str | None:
        return self.value("artist")


def _read_json(path: Path) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as exc:
        raise ProjectError(f"JSON 格式错误：{path}（第 {exc.lineno} 行）") from exc
    except OSError as exc:
        raise ProjectError(f"无法读取 {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ProjectError(f"项目配置必须是 JSON 对象：{path}")
    return data


def load_project(target: str | Path) -> Project:
    """Load a project directory, a config JSON file, or a standalone HTML file."""
    p = Path(target).expanduser()
    if not p.exists():
        raise ProjectError(f"目标不存在：{p}")
    p = p.resolve()

    if p.is_dir():
        cfg_file = p / CONFIG_NAME
        if cfg_file.is_file():
            cfg = _read_json(cfg_file)
            root = p
            entry = cfg.get("entry", "index.html")
        elif (p / "index.html").is_file():
            cfg = {}
            root = p
            entry = "index.html"
        else:
            raise ProjectError(
                f"{p} 里没有 {CONFIG_NAME} 或 index.html。"
                f"请传入一个项目目录、HTML 文件或配置文件。"
            )
    elif p.is_file() and p.suffix.lower() == ".json":
        cfg = _read_json(p)
        root = p.parent
        entry = cfg.get("entry", "index.html")
    elif p.is_file() and p.suffix.lower() in (".html", ".htm"):
        cfg = {}
        root = p.parent
        entry = p.name
    else:
        raise ProjectError(f"无法识别的目标：{p}（需要目录、.html 或 .json）")

    if not isinstance(entry, str) or not entry.strip():
        raise ProjectError("配置里的 entry 必须是一个 HTML 相对路径")
    entry_path = Path(entry) if Path(entry).is_absolute() else (root / entry).resolve()
    if not entry_path.is_file():
        raise ProjectError(f"入口 HTML 不存在：{entry_path}")
    try:
        entry_rel = entry_path.relative_to(root).as_posix()
    except ValueError as exc:
        raise ProjectError("entry 必须位于项目目录内") from exc
    return Project(root=root, entry=entry_rel, config=cfg)


def _copy_template(src: Path, dst: Path) -> None:
    ignore = shutil.ignore_patterns("dist", "*.mp4", ".DS_Store", "__pycache__", "node_modules", "htmlmotion.js")
    for item in src.iterdir():
        if item.is_dir():
            if item.name in ("dist", "node_modules", "__pycache__"):
                continue
            shutil.copytree(item, dst / item.name, dirs_exist_ok=True)
        elif item.name.endswith(".mp4") or item.name in ("htmlmotion.js", ".DS_Store"):
            continue
        else:
            shutil.copy2(item, dst / item.name)


def init_project(target: str | Path, force: bool = False) -> tuple[Path, dict]:
    """Create a fresh, runnable project from the ORBIT starter."""
    if not TEMPLATE_DIR.is_dir():
        raise ProjectError(f"找不到入门模板：{TEMPLATE_DIR}")
    if not RUNTIME_FILE.is_file():
        raise ProjectError(f"找不到运行时：{RUNTIME_FILE}")
    tgt = Path(target).expanduser().resolve()
    if tgt.exists():
        if not tgt.is_dir():
            raise ProjectError(f"目标是一个已存在的文件：{tgt}")
        if any(tgt.iterdir()) and not force:
            raise ProjectError(f"目录不为空：{tgt}（加 --force 可覆盖同名文件）")
    tgt.mkdir(parents=True, exist_ok=True)
    _copy_template(TEMPLATE_DIR, tgt)
    shutil.copy2(RUNTIME_FILE, tgt / "htmlmotion.js")

    # The repo example loads the shared runtime with a relative path. In a fresh
    # project the runtime sits next to index.html, so rewrite that reference.
    index = tgt / "index.html"
    if index.is_file():
        text = index.read_text(encoding="utf-8")
        text2 = re.sub(r"(?:\.\./)+runtime/htmlmotion\.js", "./htmlmotion.js", text)
        if text2 != text:
            index.write_text(text2, encoding="utf-8")

    name = re.sub(r"[^A-Za-z0-9._-]+", "-", tgt.name).strip("-") or "my-film"
    cfg_path = tgt / CONFIG_NAME
    if cfg_path.is_file():
        cfg = _read_json(cfg_path)
    else:
        cfg = {}
    cfg["name"] = name
    cfg["output"] = f"dist/{name}.mp4"
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return tgt, cfg
