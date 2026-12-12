"""在 @ 候选弹层里滚动翻页，看能不能翻到指定的那个人（精确昵称）。"""
import json
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1]
TARGET = sys.argv[2]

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
    key = re.sub(r"[^\w\u4e00-\u9fff]", "", TARGET)[:6] or TARGET[:2]
    page.keyboard.type(key, delay=110)
    time.sleep(2.4)

    seen = []
    hit = None
    for page_no in range(8):
        cards = page.evaluate("""() => {
          const box = document.querySelector('.atBox-inner-container');
          if (!box) return [];
          return [...box.children].map(c => {
            const r = c.getBoundingClientRect();
            return {t: (c.innerText || '').trim().replace(/\\n/g, ' | ').slice(0, 60),
                    x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2)};
          });
        }""")
        for c in cards:
            if c["t"] not in seen:
                seen.append(c["t"])
        for c in cards:
            if c["t"].replace(" | ", "").startswith(TARGET) and len(c["t"]) <= len(TARGET) + 6:
                hit = c
                break
        if hit:
            break
        box = page.evaluate("""() => {
          const b = document.querySelector('.atBox-inner-container');
          if (!b) return null;
          const r = b.getBoundingClientRect();
          return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2)};
        }""")
        if not box:
            break
        page.mouse.move(box["x"], box["y"])
        page.mouse.wheel(0, 600)
        time.sleep(1.2)

    print(json.dumps({"key": key, "unique_cards": seen[:40], "count": len(seen),
                      "hit": hit}, ensure_ascii=False, indent=2))
    ctx.close()
