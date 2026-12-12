"""只做 UI 探测：评论区 @ 弹层里能不能搜到人、点中后编辑器里长什么样（不发评论）。"""
import json
import random
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1] if len(sys.argv) > 1 else "7699427034216707658"
NAMES = sys.argv[2:] or ["不乐乐", "江川川"]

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
    w, h = 1440, 900
    if page.locator(".public-DraftEditor-content").count() == 0:
        page.mouse.click(w * 0.46, h * 0.94)
        time.sleep(2)
    ed = page.locator(".public-DraftEditor-content")
    print("编辑器数量:", ed.count())
    if ed.count() == 0:
        print(json.dumps({"error": "编辑器没挂载"}, ensure_ascii=False))
        ctx.close()
        sys.exit(0)
    ed.first.click()
    time.sleep(0.6)

    def candidates():
        return page.evaluate("""() => {
          const out = [];
          const ed = document.querySelector('.public-DraftEditor-content');
          const r = ed.getBoundingClientRect();
          for (const e of document.querySelectorAll('div,span')) {
            if (e.childElementCount) continue;
            const t = (e.innerText || '').trim();
            if (!t || t.length > 40) continue;
            const b = e.getBoundingClientRect();
            if (b.width === 0 || b.width > innerWidth * 0.45) continue;
            if (b.height < 12 || b.height > 46) continue;
            if (b.bottom > r.top + 2) continue;      // 只取编辑器上方的弹层
            if (b.top < r.top - 500) continue;
            out.push({t, x: Math.round(b.left), y: Math.round(b.top),
                      w: Math.round(b.width), h: Math.round(b.height)});
          }
          return out;
        }""")

    report = {}
    for name in NAMES:
        ed.first.click()
        page.keyboard.press("End")
        time.sleep(0.4)
        page.keyboard.type("@", delay=150)
        time.sleep(1.8)
        key = re.sub(r"[^\w\u4e00-\u9fff]", "", name)[:6] or name[:2]
        page.keyboard.type(key, delay=110)
        time.sleep(2.2)
        cands = candidates()
        report[name] = {"key": key, "candidates": cands[:12]}
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-probe.png")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ctx.close()
