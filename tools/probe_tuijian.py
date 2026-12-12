import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
payloads = []


def on_resp(r):
    u = r.url
    try:
        body = r.text()
    except Exception:
        return
    if '"aweme_list"' not in body:
        return
    payloads.append((u.split("?")[0], body))


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("response", on_resp)
    page.goto('https://www.douyin.com/jingxuan', wait_until='load', timeout=45000)
    time.sleep(6)
    for nm in ('取消', '我知道了'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass

    # 点左侧导航「推荐」
    try:
        page.locator('a:has-text("推荐")').first.click(timeout=8000)
    except Exception as e:
        print('点推荐失败', e)
    time.sleep(6)
    print('url:', page.url)
    page.screenshot(path=str(OUT / 'probe-tuijian.png'))

    items = []
    for u, txt in payloads:
        try:
            data = json.loads(txt)
        except Exception:
            continue
        for it in data.get('aweme_list') or []:
            st = it.get('statistics') or {}
            cov = ((it.get('video') or {}).get('cover') or {}).get('url_list') or []
            items.append({'id': it.get('aweme_id'), 'desc': (it.get('desc') or '')[:44],
                          'digg': st.get('digg_count'), 'cover': cov[0] if cov else '',
                          'src': u.split('/')[-2]})
    ids = {}
    for i in items:
        if i['id']:
            ids[i['id']] = i
    items = list(ids.values())
    print('接口:', sorted({i['src'] for i in items}))
    print('条目', len(items), '| 60万以上', sum(1 for i in items if (i['digg'] or 0) >= 600000))
    for i in sorted(items, key=lambda x: x['digg'] or 0, reverse=True)[:10]:
        print(i['digg'], i['desc'])
    Path(OUT / 'tuijian.json').write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding='utf-8')
    ctx.close()
