import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
TEXT = '这条是大肥鱼自己来打卡的 麻了'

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

    page.mouse.click(620, 770)
    time.sleep(2)
    print('编辑器存在:', page.locator('.public-DraftEditor-content').count())
    page.keyboard.type(TEXT, delay=90)
    time.sleep(1.5)
    print('发送前内容:', page.evaluate("() => document.querySelector('.public-DraftEditor-content').innerText"))

    page.mouse.click(946, 760)     # 粉色发送按钮
    time.sleep(4)
    body = page.inner_text('body')
    print('页面里能看到这条评论:', TEXT[:10] in body)
    page.screenshot(path=str(OUT / 'debug-post.png'))
    print('发送后编辑器内容:', repr(page.evaluate("() => { const e=document.querySelector('.public-DraftEditor-content'); return e ? e.innerText : 'none'; }")))
    ctx.close()
