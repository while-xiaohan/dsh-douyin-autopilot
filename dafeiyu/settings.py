"""配置读取 + 密钥解析。密钥不写进配置文件，运行时从大肥鱼api.txt 里取。"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # E:\AI\DeepSeek\third_party\dafeiyu-douyin
CONFIG_PATH = ROOT / "config.json"
STATE_DIR = ROOT / "state"
LOG_DIR = ROOT / "logs"
DRAFT_PATH = ROOT / "草稿.json"


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_path(p: str) -> Path:
    path = Path(p)
    return path if path.is_absolute() else (ROOT / path)


def read_key_from_file(path: Path, label: str) -> str:
    """从 大肥鱼api.txt 这种笔记里抠出一行密钥。"""
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(re.escape(label) + r"\s*[:：]\s*([0-9A-Za-z._\-]+)")
    m = pat.search(text)
    return m.group(1).strip() if m else ""


def llm_key(cfg: dict) -> str:
    """模型密钥：config 里填了就用，否则从密钥笔记里按标签抠，最后看环境变量。"""
    l = cfg.get("llm", {})
    key = (l.get("api_key") or "").strip()
    if key:
        return key
    key = read_key_from_file(resolve_path(l.get("key_file", "")), l.get("key_label", "豆包api"))
    if key:
        return key
    for env in ("ARK_API_KEY", "DOUBAO_API_KEY", "ZHIPU_API_KEY"):
        v = (os.environ.get(env) or "").strip()
        if v:
            return v
    return ""


def ensure_dirs() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    resolve_path(load_config()["runtime"]["profile_dir"]).mkdir(parents=True, exist_ok=True)
