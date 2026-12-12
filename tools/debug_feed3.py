import json
import time
from pathlib import Path

import requests
from patchright.sync_api import sync_playwright

OUT = Path(r'E:\AI\dafeiyu-douyin\logs')

JS = """() => {
  const out = [];
  const as = Array.from(document.querySelectorAll('a[href*="douyin.com/video/"]'));
  for (const a of as) {
    const href = a.getAttribute('href') || '';
    const m = href.match(/video\\/(\\d+)/);
    if (!m) continue;
    const img = a.querySelector('img');
    const txt = (a.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
    const likes = txt.find(t => /^\\d+(\\.\\d+)?万?$/.test(t)) || '';
    out.push({id: m[1], likes: likes, lines: txt.slice(0, 5),
              cover: img ? (img.src || img.getAttribute('data-src') || '') : ''});
  }
  return out;
}"""

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=r'E:\AI\dafeiyu-douyin\profile',
        headless=False, channel='chrome', slow_mo=100,
        viewport={'width': 1280, 'height': 900}, locale='zh-CN')
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto('https://www.douyin.com/?recommend=1', wait_until='domcontentloaded', timeout=45000)
    time.sleep(7)
    for _ in range(4):
        page.mouse.wheel(0, 1100)
        time.sleep(2)
    cards = page.evaluate(JS)
    # 按 id 去重
    seen, uniq = set(), []
    for c in cards:
        if c['id'] in seen:
            continue
        seen.add(c['id'])
        uniq.append(c)
    print('去重卡片:', len(uniq))
    for c in uniq[:8]:
        print('  ', c['id'], '| 赞', c['likes'], '|', ' / '.join(c['lines'][:3])[:70])
        print('      cover:', (c['cover'] or '')[:80])
    OUT.joinpath('cards-feed.json').write_text(json.dumps(uniq, ensure_ascii=False, indent=2), encoding='utf-8')
    ctx.close()

if uniq and uniq[0]['cover']:
    cover = uniq[0]['cover']
    if cover.startswith('//'):
        cover = 'https:' + cover
    lines = [l.strip() for l in Path(r'E:\AI\大肥鱼api.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    key = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')
    body = {
        'model': 'doubao-seed-evolving',
        'messages': [{'role': 'user', 'content': [
            {'type': 'image_url', 'image_url': {'url': cover}},
            {'type': 'text', 'text': '这张视频封面好看吗？0-10 打分，一句话说画面内容。只输出JSON：{"score":数字,"what":"..."}'}]}],
        'max_tokens': 120, 'thinking': {'type': 'disabled'},
    }
    r = requests.post('https://ark.cn-beijing.volces.com/api/v3/chat/completions',
                      headers={'Authorization': 'Bearer ' + key}, json=body, timeout=60)
    print('视觉调用:', r.status_code, r.text[:300])
