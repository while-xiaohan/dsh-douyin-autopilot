"""列出输入 @关键字 后页面上所有含关键字的元素（看候选弹层长什么样）。"""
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
    data = page.evaluate("""(key) => {
      const out = [];
      for (const e of document.querySelectorAll('div,span,li')) {
        const t = (e.innerText || '').trim();
        if (!t || t.length > 60 || t.indexOf(key) < 0) continue;
        const b = e.getBoundingClientRect();
        if (b.width === 0) continue;
        let chain = [];
        let p = e;
        for (let i = 0; i < 3 && p; i++, p = p.parentElement) {
          chain.push((p.className||'').toString().slice(0, 40) + '|' + p.childElementCount);
        }
        out.push({t: t.replace(/\\n/g, ' | ').slice(0, 50),
                  x: Math.round(b.left), y: Math.round(b.top),
                  w: Math.round(b.width), h: Math.round(b.height), chain});
      }
      return out.slice(0, 25);
    }""", key)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    ctx.close()
