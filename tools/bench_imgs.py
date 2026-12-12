"""同一条 prompt，比较 1 张图 vs 2 张图 会不会触发思考。"""
import json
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
    cards = [c for c in cards if c['digg'] >= 1500000]
    cards.sort(key=lambda c: c['digg'], reverse=True)
    cards = cards[:2]
    covers = [dy.cover_data_url(c['cover']) for c in cards]
print('候选', [(c['likes'], c['title'][:24]) for c in cards])


def run(tag, n):
    content = llm.build_content(cfg, cards[:n], covers[:n])
    payload = {'model': cfg['llm']['model'],
               'messages': [{'role': 'system', 'content': llm.SYSTEM_HINT},
                            {'role': 'user', 'content': content}],
               'temperature': 0.8, 'max_tokens': 100, 'stream': False,
               'thinking': {'type': 'disabled'}}
    r = requests.post(URL, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                      json=payload, timeout=90)
    d = r.json(); u = d.get('usage') or {}
    print(f'{tag} total={u.get("total_tokens")} in={u.get("prompt_tokens")} out={u.get("completion_tokens")} '
          f'reason={u.get("completion_tokens_details", {}).get("reasoning_tokens")}')
    print('   ', ((d.get('choices') or [{}])[0].get('message') or {}).get('content'))


run('1图', 1)
run('2图', 2)
run('0图', 0) if False else None
