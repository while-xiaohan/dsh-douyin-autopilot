import json
from pathlib import Path

import requests

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
key = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')

BASE = 'https://ark.cn-beijing.volces.com/api/v3'
for m in ['doubao-seed-2-1-lite-260915', 'doubao-seed-2-0-mini-260428', 'doubao-seed-2-1-turbo-260628']:
    body = {
        'model': m,
        'messages': [
            {'role': 'system', 'content': '你只输出 JSON 数组，不要解释。'},
            {'role': 'user', 'content': '给这条视频写一句 6-20 字的评论区短评论：@某人 实测 DeepSeek 新模型，推理速度挺快（点赞3.2万，收藏8000）。只输出 JSON 数组，一个元素。'},
        ],
        'temperature': 0.8,
        'max_tokens': 120,
    }
    r = requests.post(BASE + '/chat/completions', headers={'Authorization': 'Bearer ' + key}, json=body, timeout=40)
    print('%s -> %s' % (m, r.status_code))
    if r.status_code == 200:
        d = r.json()
        print('   内容:', d['choices'][0]['message']['content'].strip()[:120])
        print('   用量:', d.get('usage'))
    else:
        print('   ', r.text[:200].replace('\n', ' '))
