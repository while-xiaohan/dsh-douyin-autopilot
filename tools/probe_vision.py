import html as H
import json
import re
from pathlib import Path

import requests

RAW = Path(r'E:\AI\dafeiyu-douyin\logs\feed-dom.html').read_text(encoding='utf-8', errors='ignore')

# 抓卡片：<a ... class="...jingxuanVideoCard..." href="//www.douyin.com/video/ID">
cards = []
for m in re.finditer(r'<a[^>]*jingxuanVideoCard[^>]*href="//www\.douyin\.com/video/(\d+)"', RAW):
    vid = m.group(1)
    seg = RAW[m.start():m.start() + 6000]
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', seg)
    cover = next((u for u in imgs if 'douyinpic' in u or 'aweme' in u or u.startswith('http')), None)
    text = re.sub(r'<[^>]+>', '|', seg)
    text = H.unescape(re.sub(r'\|+', '|', text))
    cards.append({'id': vid, 'cover': cover, 'text': text[:160]})
    if len(cards) >= 6:
        break

print('抓到卡片:', len(cards))
for c in cards:
    print('  ', c['id'], '|', (c['cover'] or '')[:70], '|', c['text'][:80])
Path(r'E:\AI\dafeiyu-douyin\logs\cards-sample.json').write_text(
    json.dumps(cards, ensure_ascii=False, indent=2), encoding='utf-8')

# 用豆包看封面
lines = [l.strip() for l in Path(r'E:\AI\大肥鱼api.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
key = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')

if cards and cards[0]['cover']:
    img = cards[0]['cover']
    if img.startswith('//'):
        img = 'https:' + img
    body = {
        'model': 'doubao-seed-evolving',
        'messages': [{
            'role': 'user',
            'content': [
                {'type': 'image_url', 'image_url': {'url': img}},
                {'type': 'text', 'text': '这张抖音封面好看吗？0-10 打分，然后一句话说画面内容。输出 JSON：{"score":数字,"what":"..."}'},
            ],
        }],
        'max_tokens': 120,
        'thinking': {'type': 'disabled'},
    }
    r = requests.post('https://ark.cn-beijing.volces.com/api/v3/chat/completions',
                      headers={'Authorization': 'Bearer ' + key}, json=body, timeout=60)
    print('视觉调用:', r.status_code)
    print(r.text[:400])
else:
    print('没有可用封面')
