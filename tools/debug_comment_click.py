import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
JS = """() => ({
  editables: Array.from(document.querySelectorAll('[contenteditable="true"]')).map(e => (e.className||'').toString().slice(0,40)),
  phs: Array.from(document.querySelectorAll('[data-placeholder],[placeholder]')).map(e => (e.getAttribute('data-placeholder')||e.getAttribute('placeholder')||'').slice(0,30)),
  shadowHosts: Array.from(document.querySelectorAll('*')).filter(e => e.shadowRoot).length
})"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/video/7691920653004067493', wait_until='load', timeout=45000)
    time.sleep(6)
    for nm in ('取消', '我知道了'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    print('初始:', page.evaluate(JS))

    # 点右侧「评论」图标
    page.mouse.click(1163, 542)
    time.sleep(3)
    print('点图标后:', page.evaluate(JS))
    page.screenshot(path=str(OUT / 'debug-click-comment.png'))

    # 点评论输入区
    page.mouse.click(620, 770)
    time.sleep(2)
    print('点输入区后:', page.evaluate(JS))
    print('activeElement:', page.evaluate("() => document.activeElement ? document.activeElement.tagName + '.' + (document.activeElement.className||'') : ''"))
    page.screenshot(path=str(OUT / 'debug-click-input.png'))
    ctx.close()
