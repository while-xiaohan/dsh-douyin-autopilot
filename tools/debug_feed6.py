import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

DUMP = """() => {
  const res = {dataE2e: [], aria: [], placeholders: []};
  for (const el of document.querySelectorAll('[data-e2e]')) {
    const v = el.getAttribute('data-e2e');
    if (res.dataE2e.length < 40 && !res.dataE2e.includes(v)) res.dataE2e.push(v);
  }
  for (const el of document.querySelectorAll('[aria-label]')) {
    const v = el.getAttribute('aria-label');
    if (res.aria.length < 30 && !res.aria.includes(v)) res.aria.push(v);
  }
  for (const el of document.querySelectorAll('[placeholder]')) {
    const v = el.getAttribute('placeholder');
    if (res.placeholders.length < 20) res.placeholders.push(v);
  }
  const cap = document.querySelector('[data-e2e="feed-video-desc"], [data-e2e="video-desc"], h1');
  res.caption = cap ? cap.innerText.slice(0, 120) : '';
  res.url = location.href;
  return res;
}"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/?recommend=1', wait_until='load', timeout=45000)
    time.sleep(8)
    for nm in ('我知道了', '知道了', '取消'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click()
                print('关掉引导:', nm)
                time.sleep(2)
        except Exception:
            pass
    d = page.evaluate(DUMP)
    print(json.dumps(d, ensure_ascii=False, indent=1)[:1500])
    print('--- 可能的评论按钮 ---')
    for sel in ('[data-e2e="comment-icon"]', '[aria-label*="评论"]', 'button:has-text("评论")',
                '[placeholder*="善语"]', '[placeholder*="评论"]', 'div[contenteditable="true"]'):
        try:
            print('  %-34s %d' % (sel, page.locator(sel).count()))
        except Exception as e:
            print('  %-34s err %s' % (sel, e))
    page.screenshot(path=str(OUT / 'debug-feed6.png'))
    ctx.close()
