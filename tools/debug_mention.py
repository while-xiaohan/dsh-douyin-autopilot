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
    time.sleep(6)
    for nm in ('取消', '我知道了'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass

    w, h = page.viewport_size['width'], page.viewport_size['height']
    page.mouse.click(w * 0.484, h * 0.855)
    time.sleep(2)
    page.keyboard.type('@', delay=120)
    time.sleep(2.5)
    print('不乐乐 元素数:', page.get_by_text('不乐乐', exact=False).count())
    js = """() => {
        const out = [];
        document.querySelectorAll('div,li').forEach(e => {
           if (e.children.length === 0) {
             const t = (e.innerText || '').trim();
             if (t && t.length < 20) out.push(t);
           }
        });
        return out.slice(0, 60);
    }"""
    print('候选文本:', page.evaluate(js))
    page.screenshot(path=str(OUT / 'debug-mention.png'))
    ctx.close()
