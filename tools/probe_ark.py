import json
from pathlib import Path

import requests

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
doubao = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')
ark = next((l for l in lines if l.startswith('ark-')), '')

BASE = 'https://ark.cn-beijing.volces.com/api/v3'
MODELS = [
    'doubao-seed-1-6-flash-250615',
    'doubao-seed-1-6-250615',
    'doubao-seed-1-8-250815',
    'doubao-1-5-pro-32k-250115',
    'doubao-pro-32k',
]


def probe(key, label):
    print('=' * 60)
    print('key:', label, len(key))
    try:
        r = requests.get(BASE + '/models', headers={'Authorization': 'Bearer ' + key}, timeout=20)
        print('GET /models ->', r.status_code, r.text[:160])
    except Exception as e:
        print('GET /models err', e)
    for m in MODELS:
        body = {'model': m, 'messages': [{'role': 'user', 'content': '回一个字：好'}], 'max_tokens': 4}
        try:
            r = requests.post(BASE + '/chat/completions', headers={'Authorization': 'Bearer ' + key}, json=body, timeout=30)
            txt = r.text[:200].replace('\n', ' ')
            print('  %-32s -> %s  %s' % (m, r.status_code, txt))
            if r.status_code == 200:
                print('  ✔ 可用模型:', m)
                return m
        except Exception as e:
            print('  %-32s -> err %s' % (m, e))
    return None


ok1 = probe(doubao, '豆包api(158)')
ok2 = probe(ark, 'ark行(46)') if ark else None
print('=' * 60)
print('结果：豆包api =', ok1, '| ark =', ok2)
