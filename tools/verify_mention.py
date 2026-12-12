import json
import time
from pathlib import Path

from patchright.sync_api import sync_playwright

ST = json.loads(Path(r'E:\AI\dafeiyu-douyin\state\state.json').read_text(encoding='utf-8'))
vid = max(ST['commented'].items(), key=lambda kv: kv[1]['ts'])[0]
print('检查视频', vid)

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile', headless=False, channel='chrome',
        slow_mo=100, viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f'https://www.douyin.com/video/{vid}', wait_until='load', timeout=45000)
    time.sleep(6)
    body = page.inner_text('body')
    print('页面有“不乐乐”:', '不乐乐' in body)
    print('我的评论行:', [l for l in body.split('\n') if '不乐乐' in l][:5])
    page.screenshot(path=r'E:\AI\dafeiyu-douyin\logs\verify-mention.png')
    ctx.close()
