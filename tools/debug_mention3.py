import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
NAME = '不乐乐'
BODY = '这身蓝发女仆装的氛围感是真顶，麻了'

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
    page.keyboard.type(NAME, delay=120)
    time.sleep(2.5)

    # 在弹层那一条里找名字：纵向落在评论框下方 60~120px
    pick = None
    for i in range(min(page.get_by_text(NAME, exact=True).count(), 12)):
        bb = page.get_by_text(NAME, exact=True).nth(i).bounding_box()
        if bb and 840 <= bb['y'] <= 890 and 250 <= bb['x'] <= 820:
            pick = bb
            break
    print('选中候选:', pick)
    if pick:
        page.mouse.click(pick['x'] + pick['width'] / 2, pick['y'] + pick['height'] / 2)
    time.sleep(2)
    print('插入后编辑器:', repr(page.evaluate("() => { const e=document.querySelector('.public-DraftEditor-content'); return e?e.innerText:'none'; }")))
    page.screenshot(path=str(OUT / 'debug-mention3.png'))

    page.keyboard.type(BODY, delay=90)
    time.sleep(1.5)
    print('发送前:', repr(page.evaluate("() => document.querySelector('.public-DraftEditor-content').innerText")))
    page.mouse.click(w * 0.739, h * 0.844)
    time.sleep(4)
    print('已发布:', (NAME in page.inner_text('body')))
    page.screenshot(path=str(OUT / 'debug-mention4.png'))
    ctx.close()
