import time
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
    url = page.evaluate("""() => {
      const imgs = Array.from(document.querySelectorAll('a[href*="/video/"] img'));
      return imgs.map(i => i.currentSrc || i.src).slice(0,3);
    }""")
    print('src:', url)
    res = page.evaluate("""async (u) => {
      try { const r = await fetch(u, {credentials:'include'});
        return [r.status, (await r.blob()).size];
      } catch(e) { return ['err', String(e)]; }
    }""", url[0] if url else '')
    print('fetch:', res)
    ctx.close()
