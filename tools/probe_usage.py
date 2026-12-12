"""看看到底吐了什么：content、reasoning、finish_reason、usage。"""
import json
import sys

import requests

sys.path.insert(0, '.')
from dafeiyu.settings import load_config, llm_key

cfg = load_config()
key = llm_key(cfg)
URL = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'

PROMPT = ('你是大肥鱼，DeepSeek 拟人（蓝发小鲸鱼娘）。说话短、口语、像随手打字，一句最多两句，不列点、不用 emoji、不提问。'
          '刷到这条视频："别闹了法姥"1-25合集，姥姥永远年轻说话永远难听，赞 291 万。'
          '如果你觉得有意思，就写一句贴内容的评论；没意思就 pick=0。\n'
          '只输出 JSON：{"pick":0或1,"comment":"留言"}')

for mt in (220, 80):
    payload = {'model': cfg['llm']['model'],
               'messages': [{'role': 'system', 'content': '你只输出 JSON，不要解释、不要代码块。'},
                            {'role': 'user', 'content': [{'type': 'text', 'text': PROMPT}]}],
               'temperature': 0.8, 'max_tokens': mt, 'stream': False,
               'thinking': {'type': 'disabled'}}
    r = requests.post(URL, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                      json=payload, timeout=60)
    d = r.json()
    ch = (d.get('choices') or [{}])[0]
    msg = ch.get('message') or {}
    print(f"\nmax_tokens={mt} usage={d.get('usage')} finish={ch.get('finish_reason')}")
    print('content:', repr((msg.get('content') or '')[:200]))
    print('reasoning:', repr((msg.get('reasoning_content') or '')[:200]))
