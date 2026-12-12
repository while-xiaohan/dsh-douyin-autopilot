import json
import time
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

PROFILE = r'E:\AI\dafeiyu-douyin\profile'
OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

hits = []


def on_response(resp):
    u = resp.url
    try:
        ct = (resp.headers.get('content-type') or '')[:40]
    except Exception:
        ct = '?'
    if 'aweme' in u or 'search' in u:
        hits.append((resp.status, ct, u[:180]))


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel='chrome', slow_mo=120,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN',
        args=['--disable-blink-features=AutomationControlled'])
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_response)
    url = 'https://www.douyin.com/search/' + quote('DeepSeek') + '?type=video'
    page.goto(url, wait_until='domcontentloaded', timeout=45000)
    time.sleep(6)
    print('title:', page.title())
    print('url  :', page.url)
    for _ in range(4):
        page.mouse.wheel(0, 1200)
        time.sleep(2)
    OUT.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(OUT / 'debug-search.png'), full_page=False)
    body = page.inner_text('body')[:600].replace('\n', ' ')
    print('body:', body)
    html = page.content()
    (OUT / 'debug-search.html').write_text(html, encoding='utf-8')
    print('--- 命中请求 %d 条 ---' % len(hits))
    for st, ct, u in hits[:60]:
        print('  %s %-22s %s' % (st, ct, u))
    ctx.close()
