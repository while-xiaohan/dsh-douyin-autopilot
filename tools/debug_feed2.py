import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
urls = []
cards_info = []

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')

    def on_response(resp):
        ct = (resp.headers.get('content-type') or '').lower()
        if 'json' in ct:
            urls.append((resp.status, resp.url[:140]))

    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_response)
    page.goto('https://www.douyin.com/?recommend=1', wait_until='domcontentloaded', timeout=45000)
    time.sleep(6)
    for _ in range(3):
        page.mouse.wheel(0, 1000)
        time.sleep(2)

    print('--- JSON 请求 %d ---' % len(urls))
    for st, u in urls[:30]:
        print('  ', st, u)

    info = page.evaluate("""() => {
      const out = [];
      const cand = Array.from(document.querySelectorAll('div,li')).filter(e => {
        const t = e.innerText || '';
        return t.length > 30 && t.includes('\\n') && /\\d/.test(t) && e.querySelectorAll('img').length >= 1;
      });
      for (const e of cand.slice(0, 12)) {
        out.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,80),
                  text: (e.innerText||'').slice(0,90).replace(/\\n/g,' | '),
                  imgs: e.querySelectorAll('img').length,
                  hasLink: !!e.querySelector('a')});
      }
      return out;
    }""")
    print('--- 卡片候选 %d ---' % len(info))
    for i in info:
        print('  ', i)

    html = page.content()
    (OUT / 'feed-dom.html').write_text(html, encoding='utf-8')
    print('html 已存，长度', len(html))
    ctx.close()
