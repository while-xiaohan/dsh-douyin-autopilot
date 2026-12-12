"""试不同关思考写法，看哪个能把 reasoning_tokens 压到 0。"""
import sys

import requests

sys.path.insert(0, '.')
from dafeiyu import llm
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import load_config, llm_key

cfg = load_config()
key = llm_key(cfg)
URL = cfg['llm']['base_url'].rstrip('/') + '/chat/completions'

with DouyinSession(cfg) as dy:
    cards = dy.collect_feed(scrolls=2)
    cards = [c for c in cards if c['digg'] >= 1000000]
    cards.sort(key=lambda c: c['digg'], reverse=True)
    cards = cards[:2]
    covers = [dy.cover_data_url(c['cover']) for c in cards]
print('候选', [(c['likes'], c['title'][:20]) for c in cards])

content = llm.build_content(cfg, cards, covers)
base = {'model': cfg['llm']['model'],
        'messages': [{'role': 'system', 'content': llm.SYSTEM_HINT},
                     {'role': 'user', 'content': content}],
        'temperature': 0.8, 'max_tokens': 100, 'stream': False}

variants = {
    'thinking.disabled': {'thinking': {'type': 'disabled'}},
    'thinking=false': {'thinking': False},
    'enable_thinking=false': {'enable_thinking': False},
    'reasoning_effort=minimal': {'reasoning_effort': 'minimal'},
}

for tag, extra in variants.items():
    payload = dict(base, **extra)
    r = requests.post(URL, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                      json=payload, timeout=90)
    if r.status_code != 200:
        print(f'{tag}: HTTP {r.status_code} {r.text[:120]}')
        continue
    d = r.json(); u = d.get('usage') or {}
    print(f'{tag:<26} total={u.get("total_tokens")} in={u.get("prompt_tokens")} out={u.get("completion_tokens")} '
          f'reason={u.get("completion_tokens_details", {}).get("reasoning_tokens")}')
