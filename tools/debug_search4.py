import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
SEED = '7691920653004067493'
payloads = []


def on_response(resp):
    u = resp.url
    if ('search' in u or 'aweme' in u) and 'json' in (resp.headers.get('content-type') or '').lower():
        try:
            payloads.append((u, resp.json()))
        except Exception:
            pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f'https://www.douyin.com/video/{SEED}', wait_until='domcontentloaded', timeout=45000)
    time.sleep(5)
    for name in ('取消', '稍后再说'):
        try:
            b = page.get_by_role('button', name=name)
            if b.count():
                b.first.click()
                time.sleep(1)
        except Exception:
            pass

    page.on('response', on_response)
    link = page.locator('a:has-text("#大肥鱼")').first
    print('点击话题链接...')
    link.click()
    time.sleep(6)
    for _ in range(5):
        page.mouse.wheel(0, 1200)
        time.sleep(1.8)

    print('title:', page.title())
    print('JSON 响应数:', len(payloads))
    vids = []
    for u, d in payloads:
        rows = d.get('data') if isinstance(d, dict) else None
        if not isinstance(rows, list):
            continue
        for row in rows:
            a = (row or {}).get('aweme_info') or (row or {}).get('aweme') or {}
            if isinstance(a, dict) and a.get('aweme_id'):
                st = a.get('statistics') or {}
                vids.append({'id': a['aweme_id'], 'desc': (a.get('desc') or '')[:32],
                             'author': (a.get('author') or {}).get('nickname'),
                             'likes': st.get('dig_count') or st.get('digg_count'),
                             'collect': st.get('collect_count'), 'comments': st.get('comment_count')})
    print('接口条目:', len(vids))
    for v in vids[:10]:
        print('   ', v)
    print('DOM 卡片:', page.locator('a[href*="/video/"]').count())
    page.screenshot(path=str(OUT / 'debug-search4.png'))
    ctx.close()
