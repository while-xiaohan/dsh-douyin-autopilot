"""探测 @ 候选弹层的 DOM 结构（只输入、不提交、不发评论）。"""
import json
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1]
NAME = sys.argv[2]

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
    if page.locator(".public-DraftEditor-content").count() == 0:
        page.mouse.click(1440 * 0.46, 900 * 0.94)
        time.sleep(2)
    page.locator(".public-DraftEditor-content").first.click()
    page.keyboard.type("@", delay=150)
    time.sleep(1.6)
    key = re.sub(r"[^\w\u4e00-\u9fff]", "", NAME)[:6] or NAME[:2]
    page.keyboard.type(key, delay=110)
    time.sleep(2.4)
    data = page.evaluate("""() => {
      const ed = document.querySelector('.public-DraftEditor-content');
      const r = ed.getBoundingClientRect();
      const rows = [];
      for (const e of document.querySelectorAll('[class*="mention" i], [class*="suggest" i], [class*="dropdown" i]')) {
        const b = e.getBoundingClientRect();
        if (b.width === 0) continue;
        rows.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,60),
                   t: (e.innerText||'').trim().slice(0,60).replace(/\\n/g,' | '),
                   x: Math.round(b.left), y: Math.round(b.top),
                   w: Math.round(b.width), h: Math.round(b.height)});
      }
      return {editor: {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)},
              rows: rows.slice(0, 30)};
    }""")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    ctx.close()
