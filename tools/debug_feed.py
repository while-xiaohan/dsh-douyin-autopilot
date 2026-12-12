import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
bag = []


def on_response(resp):
    u = resp.url
    if any(k in u for k in ('/tab/feed', '/web/feed', 'recommend')) and 'json' in (resp.headers.get('content-type') or '').lower():
        try:
            bag.append((u, resp.json()))
        except Exception:
            pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_response)
    page.goto('https://www.douyin.com/?recommend=1', wait_until='domcontentloaded', timeout=45000)
    time.sleep(6)
    for nm in ('取消', '稍后再说'):
        try:
            b = page.get_by_role('button', name=nm)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    print('title:', page.title())
    for i in range(6):
        page.keyboard.press('ArrowDown')
        time.sleep(2.2)
    page.screenshot(path=str(OUT / 'debug-feed.png'))

    items = []
    for u, d in bag:
        rows = d.get('data') or d.get('aweme_list') or []
        if isinstance(rows, dict):
            rows = [rows]
        for a in rows:
            if isinstance(a, dict) and a.get('aweme_id'):
                st = a.get('statistics') or {}
                items.append({
                    'id': a['aweme_id'], 'desc': (a.get('desc') or '')[:40],
                    'author': (a.get('author') or {}).get('nickname'),
                    'likes': st.get('digg_count'), 'collect': st.get('collect_count'),
                    'comments': st.get('comment_count'),
                    'cover': ((a.get('video') or {}).get('cover') or {}).get('url_list', [None])[0],
                })
    print('接口响应:', len(bag), ' 条目:', len(items))
    seen = set()
    for it in items[:10]:
        if it['id'] in seen:
            continue
        seen.add(it['id'])
        print('   ', it['desc'][:30], '| @', it['author'], '| 赞', it['likes'], '| 藏', it['collect'])
    print('DOM 视频链接:', page.locator('a[href*="/video/"]').count())
    ctx.close()
