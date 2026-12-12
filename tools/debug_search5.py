import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
SEED = '7691920653004067493'
bag = []


def on_response(resp):
    if ('search' in resp.url or 'aweme' in resp.url) and 'json' in (resp.headers.get('content-type') or '').lower():
        try:
            bag.append(resp.json())
        except Exception:
            pass


def count_items():
    n = 0
    for d in bag:
        rows = d.get('data') if isinstance(d, dict) else None
        if isinstance(rows, list):
            n += sum(1 for r in rows if isinstance(r, dict) and ((r.get('aweme_info') or {}).get('aweme_id')))
    return n


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f'https://www.douyin.com/video/{SEED}', wait_until='domcontentloaded', timeout=45000)
    time.sleep(5)
    for nm in ('取消', '稍后再说'):
        try:
            b = page.get_by_role('button', name=nm)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass

    page.on('response', on_response)
    page.locator('a:has-text("#大肥鱼")').first.click()
    time.sleep(5)
    print('第一轮 title:', page.title(), '条目:', count_items())

    # 结果页顶部搜索框换词
    box = page.locator('input[placeholder*="搜索"], input[data-e2e*="search"]').first
    print('搜索框数量:', page.locator('input').count())
    try:
        box.click()
        time.sleep(0.5)
        box.fill('')
        page.keyboard.type('深度求索', delay=80)
        page.keyboard.press('Enter')
        time.sleep(6)
        for _ in range(3):
            page.mouse.wheel(0, 1200); time.sleep(1.5)
        print('换词后 title:', page.title(), 'url:', page.url[:100])
        print('换词后累计条目:', count_items())
        page.screenshot(path=str(OUT / 'debug-search5.png'))
    except Exception as e:
        print('换词失败:', e)
    ctx.close()
