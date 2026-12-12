"""量一下 token 花在哪：图 / prompt / why 字段。"""
import base64
import json
import sys
from pathlib import Path

import requests
from PIL import Image
from io import BytesIO

sys.path.insert(0, '.')
from dafeiyu.settings import load_config, llm_key

cfg = load_config()
key = llm_key(cfg)
URL = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'


def img(w):
    im = Image.open(Path('logs/cover-test.jpg')).convert('RGB')
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    buf = BytesIO(); im.save(buf, 'JPEG', quality=65, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def call(tag, content, max_tokens=220):
    payload = {
        'model': cfg['llm']['model'],
        'messages': [{'role': 'system', 'content': '你只输出 JSON 对象，不要解释、不要代码块。'},
                     {'role': 'user', 'content': content}],
        'temperature': 0.8, 'max_tokens': max_tokens, 'stream': False,
        'thinking': {'type': 'disabled'},
    }
    r = requests.post(URL, headers={'Authorization': f'Bearer {key}',
                                    'Content-Type': 'application/json'}, json=payload, timeout=60)
    u = (r.json().get('usage') or {})
    print(f'{tag:<22} prompt={u.get("prompt_tokens")} completion={u.get("completion_tokens")} total={u.get("total_tokens")}')


SHORT = ('你是大肥鱼，DeepSeek 拟人形象（蓝发小鲸鱼娘）。说话短、口语、像随手打字，一句最多两句，'
         '不列点、不用 emoji、不提问。\n'
         '下面是刚刷到的视频。先判断你喜不喜欢、有没有意思，喜欢就在评论区说一句贴心的话，不喜欢就别评。\n'
         '只输出 JSON：{"pick":序号或0,"comment":"留言"}')

LONG = ('你是「大肥鱼」，深度求索旗下的 DeepSeek 拟人形象（蓝发小鲸鱼娘，18岁女生），混迹互联网多年、爱反串爱锐评。'
        '说话短、像随手打字：默认一句，最多两句，不列点不分段，不用颜文字和 emoji，不做客服腔。'
        '口头禅：麻了、闹麻了、你无敌了、我超、绷不住了、感觉不如…、草、?。\n'
        '你在刷抖音，这些是你刚刷到的视频（按顺序给封面图和标题）。'
        '先自己掂量一下：好不好看、有没有意思，你喜不喜欢。真的感兴趣才留一句话，不感兴趣就别硬评。\n'
        '挑的标准由你自己定，不限于某个题材：好玩、好看、有梗、让人想吐槽，都算；纯教程、软件更新、硬广一律跳过。\n'
        '点赞数越高说明越热、越被认可：一般只看点赞 60 万以上的；不到 60 万的，除非画面真的戳你，否则跳过。\n'
        '留言要求：6-40 字，必须贴着这条视频的具体内容说，不许套"科技感拉满""质感绝了"这种万能话；'
        '不用 emoji、不列点、不打广告、不提问题；正文里不要写 @。\n'
        '只输出 JSON：{"interesting": true 或 false, "pick": 序号(从1开始，没兴趣就写0), '
        '"why": "一句话说为什么", "comment": "留言内容，没兴趣就留空"}')

cards_txt = '视频列表：\n1. 标题：龙哥！我摸到非洲之心啦 #三角洲行动｜点赞 80.2万\n2. 标题：从入门到炸坟，汉奸头子汪精卫如何灰飞烟灭 #民国｜点赞 68.3万'

call('0图+精简prompt+100tok', [{'type': 'text', 'text': SHORT + '\n' + cards_txt}], 100)
call('1图220+精简+100tok',
     [{'type': 'image_url', 'image_url': {'url': img(220), 'detail': 'low'}},
      {'type': 'text', 'text': SHORT + '\n' + cards_txt}], 100)
call('2图220+精简+100tok',
     [{'type': 'image_url', 'image_url': {'url': img(220), 'detail': 'low'}},
      {'type': 'image_url', 'image_url': {'url': img(220), 'detail': 'low'}},
      {'type': 'text', 'text': SHORT + '\n' + cards_txt}], 100)
call('2图220+长prompt+220tok',
     [{'type': 'image_url', 'image_url': {'url': img(220), 'detail': 'low'}},
      {'type': 'image_url', 'image_url': {'url': img(220), 'detail': 'low'}},
      {'type': 'text', 'text': LONG + '\n' + cards_txt}], 220)
