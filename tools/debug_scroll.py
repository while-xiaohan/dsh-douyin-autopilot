import time
from patchright.sync_api import sync_playwright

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

    js = """() => {
      const ids = new Set();
      document.querySelectorAll('a[href*="/video/"]').forEach(a=>{
        const m=(a.getAttribute('href')||'').match(/video\\/(\\d+)/); if(m) ids.add(m[1]);
      });
      return ids.size;
    }"""
    print('滚动前:', page.evaluate(js))
    for i in range(4):
        page.mouse.move(1100, 700)
        page.mouse.wheel(0, 900)
        time.sleep(2.2)
        print(f'滚第{i+1}次:', page.evaluate(js))
    page.screenshot(path=r'E:\AI\dafeiyu-douyin\logs\debug-scroll.png')
    ctx.close()
