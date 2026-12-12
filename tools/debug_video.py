import time
from pathlib import Path

from patchright.sync_api import sync_playwright

VID = '7691920653004067493'   # 大肥鱼 相关，赞 18.8 万
OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f'https://www.douyin.com/video/{VID}', wait_until='domcontentloaded', timeout=45000)
    time.sleep(6)
    print('title:', page.title())
    print('url  :', page.url)
    page.screenshot(path=str(OUT / 'debug-video.png'))
    body = page.inner_text('body')
    print('body 前 500:', body[:500].replace('\n', ' | '))
    print('有评论框 placeholder:', page.get_by_placeholder('留下你的精彩评论吧').count())
    print('contenteditable 数:', page.locator('div[contenteditable="true"]').count())
    ctx.close()
