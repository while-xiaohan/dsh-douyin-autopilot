import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

SEE = """() => {
  const t = (document.body.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
  const like = t.find(s => /^\\d+(\\.\\d+)?万?$/.test(s)) || '';
  return {url: location.href, title: document.title, head: t.slice(0, 25), like};
}"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/', wait_until='load', timeout=45000)
    time.sleep(7)
    try:
        page.get_by_text('推荐', exact=True).first.click()
        print('已点推荐')
    except Exception as e:
        print('点推荐失败:', e)
    time.sleep(6)
    print('url:', page.url, '| title:', page.title())
    info = page.evaluate(SEE)
    print('like:', info['like'])
    print('head:', ' | '.join(info['head'])[:260])
    page.screenshot(path=str(OUT / 'debug-feed5-a.png'))

    page.keyboard.press('ArrowDown')
    time.sleep(4)
    info2 = page.evaluate(SEE)
    print('--- 下一条 ---')
    print('url:', info2['url'], '| like:', info2['like'])
    print('head:', ' | '.join(info2['head'])[:260])
    page.screenshot(path=str(OUT / 'debug-feed5-b.png'))
    ctx.close()
