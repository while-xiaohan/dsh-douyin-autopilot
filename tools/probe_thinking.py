import json
from pathlib import Path

import requests

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
key = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')
BASE = 'https://ark.cn-beijing.volces.com/api/v3'

PROMPT = '给这条视频写一句 6-20 字的评论区短评论：@某人 实测 DeepSeek 新模型，推理速度挺快（点赞3.2万，收藏8000）。只输出 JSON 数组，一个元素。'

VARIANTS = [
    ('lite+thinking-off', 'doubao-seed-2-1-lite-260915', {'thinking': {'type': 'disabled'}}),
    ('lite+max20', 'doubao-seed-2-1-lite-260915', {'max_tokens': 60}),
    ('glm-5-3-flash', 'glm-5-3-flash-260828', {}),
    ('qwen3-8b', 'qwen3-8b-20250429', {}),
    ('deepseek-flash-economy', 'deepseek-v4-1-flash-economy-261017', {'thinking': {'type': 'disabled'}}),
]

for label, model, extra in VARIANTS:
    body = {
        'model': model,
        'messages': [
            {'role': 'system', 'content': '你只输出 JSON 数组，不要解释。'},
            {'role': 'user', 'content': PROMPT},
        ],
        'temperature': 0.8,
        'max_tokens': extra.pop('max_tokens', 120),
    }
    body.update(extra)
    try:
        r = requests.post(BASE + '/chat/completions', headers={'Authorization': 'Bearer ' + key}, json=body, timeout=60)
        if r.status_code != 200:
            print('%-24s %s  %s' % (label, r.status_code, r.text[:120].replace('\n', ' ')))
            continue
        d = r.json()
        c = d['choices'][0]['message']['content'].strip()
        u = d.get('usage', {})
        print('%-24s OK  内容=%s' % (label, c[:60]))
        print('%-24s     prompt=%s completion=%s reasoning=%s total=%s' % (
            '', u.get('prompt_tokens'), u.get('completion_tokens'),
            (u.get('completion_tokens_details') or {}).get('reasoning_tokens'), u.get('total_tokens')))
    except Exception as e:
        print('%-24s err %s' % (label, e))
