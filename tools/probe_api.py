"""抓视频页加载时的接口 JSON，看能不能拿到 related 视频的真实点赞数。"""
import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')
hits = []


def on_resp(r):
    u = r.url
    if "/aweme/" not in u and "related" not in u:
        return
    try:
        if "json" not in (r.headers.get("content-type") or ""):
            return
        body = r.text()
        if '"aweme_list"' not in body and '"aweme_id"' not in body:
            return
        hits.append((u.split("?")[0], len(body), body[:1]))
    except Exception:
        pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("response", on_resp)
    page.goto('https://www.douyin.com/video/7691920653004067493', wait_until='load', timeout=45000)
    time.sleep(6)
    for nm in ('取消', '我知道了'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    page.mouse.wheel(0, 2000)
    time.sleep(4)
    for h in hits[:15]:
        print(h[0], h[1])
    print('总命中', len(hits))
    # 试解析最后一条
    ctx.close()
