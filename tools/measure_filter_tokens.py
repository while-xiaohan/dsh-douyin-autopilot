# -*- coding: utf-8 -*-
"""量一下：同一模型下，一段筛选文字到底吃掉多少 prompt token。
做法：发极小的请求（max_tokens=1），用「带文字的请求 - 只有一个字的请求」相减，差值就是这段文字本身。
"""
import sys
sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
import requests
from dafeiyu.settings import load_config, llm_key
from dafeiyu import budget

cfg = load_config()
key = llm_key(cfg)
l = cfg["llm"]
url = l["base_url"].rstrip("/") + "/chat/completions"
hdr = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def probe(text: str) -> dict:
    payload = {
        "model": l["model"],
        "messages": [{"role": "user", "content": text}],
        "max_tokens": 1,
        "temperature": 0,
        "stream": False,
        "thinking": {"type": "disabled"},
    }
    r = requests.post(url, headers=hdr, json=payload, timeout=60)
    r.raise_for_status()
    data = r.json()
    budget.record(data.get("usage") or {})
    return data.get("usage") or {}


base = probe("x")["prompt_tokens"]
print(f"基线（内容只有 1 个字符）prompt_tokens = {base}")

cases = {
    '56 字（测过的预设）': "只挑游戏实况、搞笑整活、离谱操作这类；不要带货、不要明星八卦、不要纯舞蹈；有剧情或反转的优先，画面糙一点没关系。",
    '100 字样例': "只挑游戏实况、搞笑整活、离谱操作、科技数码测评、音乐现场这类视频；不要带货口播、不要明星八卦、不要纯舞蹈、不要纯鸡汤口播；有剧情反转、有手工或技术含量的优先，画质糙一点、没字幕都没关系，只要内容有意思就行。",
}
for name, txt in cases.items():
    pt = probe(txt)["prompt_tokens"] - base
    print(f"{name}: {len(txt)} 字 -> +{pt} tokens（每 100 字约 +{pt/len(txt)*100:.0f}）")

# 实际提示词里那层壳：'\n挑选要求（比点赞门槛优先，不符合就别选）：' + 文字
shell = "\n挑选要求（比点赞门槛优先，不符合就别选）："
s_pt = probe(shell)["prompt_tokens"] - base
print(f"外壳（{len(shell)} 字）: +{s_pt} tokens")
