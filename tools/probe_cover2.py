import time
import requests
from pathlib import Path
from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/video/7691920653004067493', wait_until='load', timeout=45000)
    time.sleep(5)
    url = page.evaluate("""() => { const i=document.querySelector('a[href*="/video/"] img'); return i? (i.currentSrc||i.src):''; }""")

    r = ctx.request.get(url, headers={'Referer': 'https://www.douyin.com/'})
    print('ctx.request:', r.status, len(r.body()) if r.ok else r.text()[:100])

    try:
        rr = requests.get(url, headers={'Referer': 'https://www.douyin.com/',
                 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}, timeout=15)
        print('requests:', rr.status_code, len(rr.content))
        if rr.ok:
            (OUT / 'cover-test.jpg').write_bytes(rr.content)
    except Exception as e:
        print('requests err:', e)
    ctx.close()
