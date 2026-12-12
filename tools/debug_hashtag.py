import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
VID = '7691920653004067493'

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f'https://www.douyin.com/video/{VID}', wait_until='domcontentloaded', timeout=45000)
    time.sleep(5)
    for name in ('取消', '稍后再说'):
        try:
            btn = page.get_by_role('button', name=name)
            if btn.count():
                btn.first.click()
                print('已关弹窗:', name)
                time.sleep(1)
        except Exception:
            pass

    tag = page.locator('a:has-text("#大肥鱼")').first
    print('话题链接数:', page.locator('a:has-text("#大肥鱼")').count())
    if tag.count():
        href = tag.get_attribute('href')
        print('话题 href:', href)
        tag.click()
        time.sleep(6)
        print('跳转后 title:', page.title())
        print('跳转后 url:', page.url)
        page.screenshot(path=str(OUT / 'debug-hashtag.png'))
        body = page.inner_text('body')
        print('body 片段:', body[:300].replace('\n', ' | '))
        cards = page.locator('a[href*="/video/"]').count()
        print('页面视频链接数:', cards)
    ctx.close()
