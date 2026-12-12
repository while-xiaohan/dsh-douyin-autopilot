import time
from pathlib import Path
from urllib.parse import quote

from patchright.sync_api import sync_playwright

PROFILE = r'E:\AI\dafeiyu-douyin\profile'
OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
hits = []


def on_response(resp):
    u = resp.url
    if 'aweme' in u or '/search' in u:
        try:
            ct = (resp.headers.get('content-type') or '')[:28]
        except Exception:
            ct = '?'
        hits.append((resp.status, ct, u[:160]))


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel='chrome', slow_mo=120,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN',
        no_viewport=False)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_response)
    page.goto('https://www.douyin.com/search/' + quote('DeepSeek') + '?type=video',
              wait_until='domcontentloaded', timeout=45000)
    time.sleep(6)
    print('title:', page.title())
    for _ in range(4):
        page.mouse.wheel(0, 1200)
        time.sleep(2)
    print('body:', page.inner_text('body')[:400].replace('\n', ' '))
    page.screenshot(path=str(OUT / 'debug-search2.png'))
    print('--- 命中 %d ---' % len(hits))
    for st, ct, u in hits[:40]:
        print('  %s %-20s %s' % (st, ct, u))
    ctx.close()
