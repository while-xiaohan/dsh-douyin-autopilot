import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
NAME = '不乐乐'

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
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

    w, h = page.viewport_size['width'], page.viewport_size['height']
    page.mouse.click(w * 0.484, h * 0.855)
    time.sleep(2)
    page.keyboard.type('@', delay=150)
    time.sleep(2)
    page.keyboard.type(NAME, delay=150)
    time.sleep(2.5)
    page.screenshot(path=str(OUT / 'debug-mention2.png'))
    loc = page.get_by_text(NAME, exact=True)
    print('精确匹配数:', loc.count())
    for i in range(min(loc.count(), 4)):
        try:
            print(i, loc.nth(i).bounding_box())
        except Exception as e:
            print(i, 'err', e)
    print('编辑器内容:', repr(page.evaluate("() => { const e=document.querySelector('.public-DraftEditor-content'); return e?e.innerText:'none'; }")))
    ctx.close()
