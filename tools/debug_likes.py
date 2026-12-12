import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

JS = """() => {
  const out = [];
  for (const a of document.querySelectorAll('a[href*="/video/"]')) {
    const m = (a.getAttribute('href') || '').match(/video\\/(\\d+)/);
    if (!m) continue;
    if (!a.querySelector('img')) continue;
    let box = a;
    for (let i = 0; i < 3 && box.parentElement; i++) box = box.parentElement;
    out.push({id: m[1], boxText: (box.innerText || '').replace(/\\n/g, ' | ').slice(0, 260),
              aText: (a.innerText || '').replace(/\\n/g, ' | ').slice(0, 120),
              html: box.outerHTML.slice(0, 700)});
  }
  return out.slice(0, 6);
}"""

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
    data = page.evaluate(JS)
    for d in data[:3]:
        print('id', d['id'])
        print(' box:', d['boxText'])
        print(' a  :', d['aText'])
    page.screenshot(path=str(OUT / 'debug-likes.png'))
    ctx.close()
