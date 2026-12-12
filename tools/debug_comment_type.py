import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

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
    page.keyboard.type('这是一条不发送的测试', delay=80)
    time.sleep(1.5)
    print('发送按钮数:', page.locator('button:has-text("发送")').count())
    print('含发送的元素:', page.get_by_text('发送', exact=True).count())
    page.screenshot(path=str(OUT / 'debug-typed.png'))
    print('编辑器内容:', page.evaluate("() => { const e=document.querySelector('.public-DraftEditor-content'); return e ? e.innerText : 'none'; }"))
    # 清空，避免误发
    page.keyboard.press('Control+A')
    time.sleep(0.3)
    page.keyboard.press('Backspace')
    time.sleep(0.5)
    print('清空后:', page.evaluate("() => { const e=document.querySelector('.public-DraftEditor-content'); return e ? e.innerText : 'none'; }"))
    ctx.close()
