import json
import time
from pathlib import Path
from urllib.parse import quote

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
SEED = '7691920653004067493'
KW = 'DeepSeek'

payloads = []


def on_response(resp):
    u = resp.url
    if ('search' in u or 'aweme' in u) and 'json' in (resp.headers.get('content-type') or '').lower():
        try:
            d = resp.json()
            payloads.append((u, d))
        except Exception:
            pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_response)
    url = f'https://www.douyin.com/video/{SEED}/search/{quote(KW)}?type=general'
    page.goto(url, wait_until='domcontentloaded', timeout=45000)
    time.sleep(5)
    print('title:', page.title())
    for _ in range(5):
        page.mouse.wheel(0, 1200)
        time.sleep(1.8)
    page.screenshot(path=str(OUT / 'debug-search3.png'))

    print('--- JSON 响应 %d 个 ---' % len(payloads))
    for u, d in payloads[:6]:
        keys = list(d.keys())[:8] if isinstance(d, dict) else type(d).__name__
        print('  ', u[:110], '->', keys)

    # 提取视频条目
    vids = []
    for u, d in payloads:
        rows = d.get('data') if isinstance(d, dict) else None
        if not isinstance(rows, list):
            continue
        for row in rows:
            a = (row or {}).get('aweme_info') or (row or {}).get('aweme') or {}
            if isinstance(a, dict) and a.get('aweme_id'):
                st = a.get('statistics') or {}
                vids.append({
                    'id': a['aweme_id'],
                    'desc': (a.get('desc') or '')[:40],
                    'author': (a.get('author') or {}).get('nickname'),
                    'likes': st.get('digg_count'), 'collect': st.get('collect_count'),
                })
    print('接口取到条目:', len(vids))
    for v in vids[:8]:
        print('   ', v)

    print('DOM 卡片数:', page.locator('a[href*="/video/"]').count())
    (OUT / 'search3-payload-sample.json').write_text(
        json.dumps([{'url': u, 'keys': list(d.keys())[:10]} for u, d in payloads[:10]], ensure_ascii=False, indent=2),
        encoding='utf-8')
    ctx.close()
