"""探查评论区是否有「最新/热度」排序开关，并列出评论区头部文字。"""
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
    probe = page.evaluate("""() => {
      const W = innerWidth;
      const out = [];
      for (const e of document.querySelectorAll('div,span,button')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (!t || t.length > 12) continue;
        if (!/最新|热度|最热|全部评论|按时间|评论/.test(t)) continue;
        const r = e.getBoundingClientRect();
        if (r.width === 0) continue;
        out.push({t, x: Math.round(r.left), y: Math.round(r.top),
                  cls: (e.className || '').toString().slice(0, 40)});
      }
      return out;
    }""")
    for row in probe:
        print(row)
    ctx.close()
