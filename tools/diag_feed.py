"""诊断：推荐流为什么刷不到东西（不开 LLM，只花几秒开浏览器看一眼）。

用法：E:\Python\python.exe tools\diag_feed.py
输出：登录状态、当前 URL、拿到多少条、前几条的赞数，并截图到 logs\diag-*.png
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.douyin import DouyinSession  # noqa: E402


def main() -> int:
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    with DouyinSession(cfg) as dy:
        print("logged_in:", dy.logged_in())
        print("page url:", dy.page.url)
        t0 = time.time()
        cards = dy.collect_feed(scrolls=3)
        print("cards:", len(cards), f"({time.time() - t0:.1f}s)")
        print("page url after:", dy.page.url)
        for c in sorted(cards, key=lambda x: x.get("digg") or 0, reverse=True)[:6]:
            print("  ", c["likes"], c["title"][:30])
        shot = ROOT / "logs" / time.strftime("diag-%Y%m%d-%H%M%S.png")
        try:
            dy.page.screenshot(path=str(shot), full_page=False)
            print("shot:", shot)
        except Exception as e:
            print("shot failed:", e)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
