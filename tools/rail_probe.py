"""列出视频页右侧栏的 data-e2e 元素和数字，找出「评论数」。"""
import json
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1]

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel="chrome", slow_mo=40,
        viewport={"width": 1440, "height": 900}, locale="zh-CN")
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f"https://www.douyin.com/video/{VID}", wait_until="load", timeout=60000)
    time.sleep(8)
    for nm in ("取消", "我知道了"):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    data = page.evaluate("""() => {
      const out = [];
      for (const e of document.querySelectorAll('[data-e2e]')) {
        const r = e.getBoundingClientRect();
        if (r.width === 0) continue;
        const t = (e.innerText || '').trim().slice(0, 20);
        if (!t) continue;
        out.push({k: e.getAttribute('data-e2e'), t, x: Math.round(r.left), y: Math.round(r.top)});
      }
      return out.slice(0, 40);
    }""")
    for row in data:
        if any(w in row["k"] for w in ("comment", "like", "digg", "collect", "share")):
            print(row)
    ctx.close()