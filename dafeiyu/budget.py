"""Token 日预算：每天零点自动清零，超过上限就停手。"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .settings import STATE_DIR


def _today_file() -> Path:
    return STATE_DIR / f"budget-{dt.date.today().isoformat()}.json"


def _load() -> dict:
    f = _today_file()
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "calls": 0}


def _save(data: dict) -> None:
    _today_file().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def stats() -> dict:
    d = _load()
    d["date"] = dt.date.today().isoformat()
    return d


def limit(cfg: dict) -> int:
    return int(cfg.get("budget", {}).get("daily_token_limit", 300000))


def usable(cfg: dict) -> int:
    """留出 reserve_ratio 的安全余量后，今天还能烧多少。"""
    reserve = float(cfg.get("budget", {}).get("reserve_ratio", 0.1))
    return max(0, int(limit(cfg) * (1 - reserve)) - stats()["total_tokens"])


def can_spend(cfg: dict, estimate: int) -> bool:
    return usable(cfg) >= estimate


def record(usage: dict) -> dict:
    d = _load()
    d["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
    d["completion_tokens"] += int(usage.get("completion_tokens") or 0)
    d["total_tokens"] += int(usage.get("total_tokens") or 0)
    d["calls"] += 1
    _save(d)
    return d


def digest(cfg: dict) -> str:
    d = stats()
    return f"今日已用 {d['total_tokens']} tokens / 上限 {limit(cfg)}（{d['calls']} 次调用），还可烧 {usable(cfg)}"
