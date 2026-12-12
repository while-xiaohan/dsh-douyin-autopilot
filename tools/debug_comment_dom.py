import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

JS = """() => {
  const out = {hits: [], inputs: [], editables: []};
  const walk = (root) => {
    for (const e of root.querySelectorAll('*')) {
      const ph = e.getAttribute && (e.getAttribute('placeholder') || e.getAttribute('data-placeholder') || '');
      if (ph) out.hits.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,40), ph: ph.slice(0,40), ce: e.getAttribute('contenteditable')});
      if (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') out.inputs.push({tag: e.tagName, ph: (e.getAttribute('placeholder')||'').slice(0,30), type: e.type});
      if (e.getAttribute('contenteditable') === 'true') out.editables.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,40), ph: ph.slice(0,30)});
    }
  };
  walk(document);
  return out;
}"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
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
    d = page.evaluate(JS)
    print(json.dumps(d, ensure_ascii=False, indent=1)[:1200])
    # 点击评论图标，看看会不会展开输入框
    try:
        cnt = page.locator('[data-e2e="comment-icon"]').count()
        print('comment-icon:', cnt)
    except Exception as e:
        print('icon err', e)
    page.screenshot(path=str(Path(r'E:\AI\dafeiyu-douyin\logs') / 'debug-commentdom.png'))
    ctx.close()
