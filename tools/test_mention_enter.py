"""试验：@ 后直接回车选中第一个候选，看编辑器里是否生成真正的提及（不发评论）。"""
import json
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1]
NAMES = sys.argv[2:]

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
    ed = page.locator(".public-DraftEditor-content")
    if not ed.count():
        print("编辑器没挂载")
        ctx.close()
        sys.exit(0)

    report = {}
    for name in NAMES:
        ed.first.click()
        page.keyboard.press("End")
        time.sleep(0.5)
        page.keyboard.type("@", delay=150)
        time.sleep(1.6)
        key = re.sub(r"[^\w\u4e00-\u9fff]", "", name)[:6] or name[:2]
        page.keyboard.type(key, delay=110)
        time.sleep(2.0)
        # 弹层里第一项 + 回车
        page.keyboard.press("Enter")
        time.sleep(1.5)
        info = page.evaluate("""() => {
          const ed = document.querySelector('.public-DraftEditor-content');
          if (!ed) return {err: 'no editor'};
          const html = ed.innerHTML;
          const spans = [...ed.querySelectorAll('span')].map(s => ({
            t: (s.innerText||'').trim().slice(0,20),
            cls: (s.className||'').toString().slice(0,50),
            de: s.getAttribute('data-entity-key'),
            dm: s.getAttribute('data-mention')}))
            .filter(x => x.t.startsWith('@') || (x.cls||'').includes('mention'));
          return {text: (ed.innerText||'').slice(0,80), html: html.slice(0, 900), spans};
        }""")
        report[name] = info
        # 清空，试下一个
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        time.sleep(0.6)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ctx.close()
