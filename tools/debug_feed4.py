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
    page.goto('https://www.douyin.com/?recommend=1', wait_until='load', timeout=45000)
    time.sleep(8)
    print('title:', page.title())
    print('url:', page.url)
    print('a 总数:', page.locator('a').count())
    print('a[href*=video]:', page.locator('a[href*="video"]').count())
    print('jingxuanVideoCard:', page.locator('a.jingxuanVideoCard').count())
    print('img 数:', page.locator('img').count())
    body = page.inner_text('body')[:300].replace('\n', ' | ')
    print('body:', body)
    page.screenshot(path=str(OUT / 'debug-feed4.png'))
    ctx.close()
