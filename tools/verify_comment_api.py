"""查这条评论到底在不在线上：抓 comment/list 接口，按文案搜。"""
import json
import sys
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

VID = '7690210723795853050'
TEXT = '这小白猫直勾勾盯着镜头，下一秒真要凑上来了，绷不住了'
pages = []


def on_resp(r):
    if '/aweme/v1/web/comment/list/' in r.url:
        try:
            pages.append(json.loads(r.text()))
        except Exception:
            pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on('response', on_resp)
    page.goto(f'https://www.douyin.com/video/{VID}', wait_until='load', timeout=45000)
    time.sleep(7)
    for nm in ('取消', '我知道了'):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    page.mouse.wheel(0, 1500)
    time.sleep(3)

    found = []
    total = 0
    for d in pages:
        for c in d.get('comments') or []:
            total += 1
            txt = (c.get('text') or '')
            if '小白猫直勾勾' in txt:
                found.append((c.get('user', {}).get('nickname'), txt[:40],
                              c.get('cid'), c.get('create_time'), c.get('status')))
    print('抓到评论条数', total, '| 命中', len(found))
    for f in found:
        print(f)
    body = page.inner_text('body')
    print('页面上能看到文案:', '小白猫直勾勾' in body)
    print('页面显示评论总数:', [l for l in body.split('\n') if '评论' in l][:0])
    page.screenshot(path=r'E:\AI\dafeiyu-douyin\logs\verify-cat.png')
    ctx.close()
