import time
from pathlib import Path

import requests

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
key = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')
BASE = 'https://ark.cn-beijing.volces.com/api/v3'

PROMPT = ('给这条视频写一句 6-20 字的评论区短评论：@某人 实测 DeepSeek 新模型，推理速度挺快'
          '（点赞3.2万，收藏8000）。只输出 JSON 数组，一个元素。')

for label, extra in (('evolving + 关思考', {'thinking': {'type': 'disabled'}}),
                     ('evolving + 默认', {})):
    body = {
        'model': 'doubao-seed-evolving',
        'messages': [{'role': 'system', 'content': '你只输出 JSON 数组，不要解释。'},
                     {'role': 'user', 'content': PROMPT}],
        'temperature': 0.8,
        'max_tokens': 220,
    }
    body.update(extra)
    t0 = time.time()
    try:
        r = requests.post(BASE + '/chat/completions',
                          headers={'Authorization': 'Bearer ' + key}, json=body, timeout=90)
        dt = time.time() - t0
        if r.status_code != 200:
            print('%-16s %s  %s' % (label, r.status_code, r.text[:200].replace('\n', ' ')))
            continue
        d = r.json()
        u = d.get('usage', {})
        c = d['choices'][0]['message']['content'].strip()
        print('%-16s %.1fs 内容=%s' % (label, dt, c[:80]))
        print('%-16s prompt=%s completion=%s reasoning=%s total=%s' % (
            '', u.get('prompt_tokens'), u.get('completion_tokens'),
            (u.get('completion_tokens_details') or {}).get('reasoning_tokens'), u.get('total_tokens')))
    except Exception as e:
        print('%-16s err %s' % (label, e))
