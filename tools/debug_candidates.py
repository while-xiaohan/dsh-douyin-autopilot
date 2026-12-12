import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

JS = """() => Array.from(document.querySelectorAll('a[href*="/video/"]')).slice(0, 8).map(a => ({
  href: a.getAttribute('href'),
  text: (a.innerText || ''),
  imgs: a.querySelectorAll('img').length,
  img0: (a.querySelector('img') || {}).src || '',
  cls: (a.className || '').toString().slice(0, 50)
}))"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/video/7653061618109350821', wait_until='load', timeout=45000)
    time.sleep(6)
    data = page.evaluate(JS)
    print('anchor 数:', len(data))
    for d in data:
        print('---')
        print(' href:', d['href'])
        print(' cls :', d['cls'], '| imgs', d['imgs'])
        print(' text:', json.dumps(d['text'], ensure_ascii=False)[:180])
        print(' img :', (d['img0'] or '')[:80])
    page.screenshot(path=str(Path(r'E:\AI\dafeiyu-douyin\logs') / 'debug-cand.png'))
    ctx.close()
