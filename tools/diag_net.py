"""诊断 2：推荐流/精选页一直「加载中」时，看清是哪些请求挂了。

用法：E:\Python\python.exe tools\diag_net.py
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
        page = dy.page

        def on_resp(r):
            if "douyin.com" not in r.url:
                return
            if "aweme" in r.url or "feed" in r.url or r.status >= 400:
                print(f"RESP {r.status} {r.url.split('?')[0][-90:]}")

        def on_fail(r):
            if "douyin" in r.url:
                print(f"FAIL {r.url.split('?')[0][-90:]} -> {r.failure}")

        page.on("response", on_resp)
        page.on("requestfailed", on_fail)
        page.on("console", lambda m: print(f"CONSOLE {m.type}: {m.text[:120]}") if m.type in ("error", "warning") else None)

        print("goto jingxuan")
        page.goto("https://www.douyin.com/jingxuan", wait_until="load", timeout=45000)
        for i in range(6):
            time.sleep(5)
            print(f"  t+{(i + 1) * 5}s url={page.url}")
            if i == 2:
                print("  cards(now):", page.evaluate("document.querySelectorAll('a[href*=\"/video/\"]').length"))
        shot = ROOT / "logs" / time.strftime("diagnet-%Y%m%d-%H%M%S.png")
        page.screenshot(path=str(shot))
        print("shot:", shot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
