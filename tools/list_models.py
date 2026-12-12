import json
from pathlib import Path

import requests

p = Path(r'E:\AI\大肥鱼api.txt')
lines = [l.strip() for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
doubao = next((l.split('：', 1)[1] for l in lines if l.startswith('豆包api')), '')

BASE = 'https://ark.cn-beijing.volces.com/api/v3'
r = requests.get(BASE + '/models', headers={'Authorization': 'Bearer ' + doubao}, timeout=30)
data = r.json().get('data', [])
print('模型数:', len(data))
chat = []
for m in data:
    dom = m.get('domain') or ''
    sup = m.get('api_supported') or {}
    cid = m.get('id') or ''
    if 'chat' in ' '.join(sup.keys()).lower() or dom.lower() in ('chat', 'llm', 'foundation'):
        chat.append((cid, dom, sorted(sup.keys())))
print('--- chat 候选 ---')
for cid, dom, sup in chat:
    print('  %-46s %-12s %s' % (cid, dom, ','.join(sup)))
print('--- 全部 id（前 40）---')
for m in data[:40]:
    print('  %-46s domain=%s' % (m.get('id'), m.get('domain')))
