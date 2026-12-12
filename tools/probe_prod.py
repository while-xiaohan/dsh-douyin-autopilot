import json
import sys

import requests

sys.path.insert(0, '.')
from dafeiyu import llm
from dafeiyu.settings import load_config, llm_key

cfg = load_config()
key = llm_key(cfg)
cards = [
    {"id": "1", "title": "《别闹了法姥》1-25合集精选，姥姥永远年轻说话永远难听", "likes": "291.0万"},
]
cover = ''
try:
    from dafeiyu.douyin import DouyinSession
    with DouyinSession(cfg) as dy:
        dy.open_video('7711169520555134234')
        ce = dy.candidates()
        if ce:
            cover = dy.cover_data_url(ce[0]['cover'])
except Exception as e:
    print('cover fail', e)
print('cover len', len(cover))

content = llm.build_content(cfg, cards, [cover])
print('content parts', [(p['type'], (p.get('image_url') or {}).get('detail')) for p in content])

l = cfg['llm']
payload = {'model': l['model'],
           'messages': [{'role': 'system', 'content': llm.SYSTEM_HINT},
                        {'role': 'user', 'content': content}],
           'temperature': float(l.get('temperature', 0.8)),
           'max_tokens': int(l.get('max_tokens', 220)), 'stream': False}
if l.get('thinking') is False:
    payload['thinking'] = {'type': 'disabled'}
r = requests.post(l['base_url'].rstrip('/') + '/chat/completions',
                  headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                  json=payload, timeout=90)
d = r.json()
print('usage:', json.dumps(d.get('usage'), ensure_ascii=False))
print('content:', ((d.get('choices') or [{}])[0].get('message') or {}).get('content'))
