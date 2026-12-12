"""带图时思考能不能压：max_tokens 两个档位各跑两次，看 JSON 是否完整。"""
import base64
import json
import sys
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

sys.path.insert(0, '.')
from dafeiyu.settings import load_config, llm_key

cfg = load_config()
key = llm_key(cfg)
URL = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'


def img(w, p='logs/cover-test.jpg'):
    im = Image.open(Path(p)).convert('RGB')
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    buf = BytesIO(); im.save(buf, 'JPEG', quality=60, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


PROMPT = ('你是大肥鱼，DeepSeek 拟人（蓝发小鲸鱼娘）。说话短、口语、像随手打字，一句最多两句，不列点、不用 emoji、不提问。\n'
          '下面这条视频：标题「别闹了法姥 1-25合集，姥姥永远年轻说话永远难听」，点赞 291 万。给你封面图。\n'
          '觉得有意思就写一句贴画面的评论，没意思就 pick=0。\n'
          '只输出 JSON：{"pick":0或1,"comment":"留言"}')

body_img = [{'type': 'image_url', 'image_url': {'url': img(180), 'detail': 'low'}},
            {'type': 'text', 'text': PROMPT}]

for mt in (200, 300):
    for k in range(2):
        payload = {'model': cfg['llm']['model'],
                   'messages': [{'role': 'system', 'content': '你只输出 JSON，不要解释、不要代码块。'},
                                {'role': 'user', 'content': body_img}],
                   'temperature': 0.8, 'max_tokens': mt, 'stream': False,
                   'thinking': {'type': 'disabled'}}
        r = requests.post(URL, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                          json=payload, timeout=90)
        d = r.json(); ch = (d.get('choices') or [{}])[0]
        u = d.get('usage') or {}
        txt = (ch.get('message') or {}).get('content') or ''
        ok = txt.strip().startswith('{') and txt.strip().endswith('}')
        print(f'mt={mt} #{k+1} total={u.get("total_tokens")} out={u.get("completion_tokens")} '
              f'reason={u.get("completion_tokens_details", {}).get("reasoning_tokens")} json_ok={ok}')
        print('   ', txt[:120].replace('\n', ' '))
