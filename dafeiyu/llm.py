"""豆包（火山方舟）调用：看图挑视频 + 写一条大肥鱼风格的评论。

省 token 要点：
1. thinking=disabled（开着思考一句话能烧 1200 token，关了只要 100 出头）
2. 一次请求同时完成「挑哪条」+「写评论」，不用先挑再写
3. 封面图限制张数，prompt 只带标题和点赞数
4. 每天预算封顶，超了就停
"""
from __future__ import annotations

import json
import re
import time

import requests

from . import budget
from .settings import llm_key, read_key_from_file, resolve_path

SYSTEM_HINT = "你只输出 JSON 对象，不要解释、不要代码块。"

SELECT_RULE = """选片规则（每条都要过一遍，在心里打分，不要把分数写出来）：
1. 跟「挑选方向」贴不贴：正好说到方向里的主题 3 分，沾边 1 分，跑题 0 分。
   候选里带的「方向命中 N 词」是关键词统计，N 越多通常越贴题，但仍要自己判真假，别被关键词堆砌骗了。
2. 有没有具体能评论的东西：封面/标题里能看到具体画面、动作、台词、情绪 2 分；只有标题或看不清 0~1 分。
3. 标题党、纯广告、纯文字没画面、明显跑题：扣 1~3 分。
4. 全部候选比完再定，不要看前两条就下单；同分选你最有具体话可说的那条，
   不要因为排在第一位、或点赞最高就选。"""

TEMPLATE = """{persona}
下面是从首页筛出来的候选视频。点赞只是入场门槛，不是选片依据。
{filter_rule}
{select_rule}
如果你确实都没兴趣，pick=0；但只要有一条值得说，就选最值得说的那条。
留言 {min_chars}-{max_chars} 字，口语短句、最多两句。必须落到一个具体画面、动作、台词或情绪上，不能只复述标题，也不能空泛地说“氛围/好看/喜欢/上头”。不用 emoji、不列点、不打广告、不提问{mention_rule}。
只输出 JSON：{{"pick":序号(从1开始，没兴趣写0),"comment":"留言"}}"""

FORCE_TEMPLATE = """{persona}
下面这些视频已经过了点赞门槛，是这一轮从首页批量筛出来的候选。你必须选一条，pick 不能写 0。
{filter_rule}
{select_rule}
选相对最合适、最有具体内容可说的那条；不要因为排在第一位或赞最高就选，也不要选封面看不清、只能复述标题的。
留言 {min_chars}-{max_chars} 字，口语短句、最多两句。必须落到一个具体画面、动作、台词或情绪上，不能只复述标题，也不能空泛地说“氛围/好看/喜欢/上头”。不用 emoji、不列点、不打广告、不提问{mention_rule}。
只输出 JSON：{{"pick":序号(从1开始，必须大于0),"comment":"留言"}}"""


def build_content(cfg: dict, cards: list[dict], covers: list[str],
                  recent: list[str] | None = None, require_one: bool = False,
                  extra: str = "") -> list[dict]:
    c = cfg["comment"]
    mention_rule = "\n- 正文里不要写 @，提及由程序自己加"
    ftext = str((cfg.get("filter") or {}).get("text") or "").strip()
    filter_rule = ("\n主要挑选方向（不符合的降分，不要硬选）：" + ftext) if ftext else ""
    tpl = FORCE_TEMPLATE if require_one else TEMPLATE
    txt = tpl.format(
        persona=c["persona"], min_chars=c["min_chars"], max_chars=c["max_chars"],
        mention_rule=mention_rule, filter_rule=filter_rule, select_rule=SELECT_RULE,
    )
    if recent:
        txt += ("\n最近发过的评论（换新说法，别重复这些句式和口癖，尤其别再用同样的开头、结尾词）：\n"
                + "\n".join(f"- {r}" for r in recent[:8]) + "\n")
    txt += ("\n硬性要求：不许出现「这个视频」「这段画面」「看起来很」「适合…的场景」「让人…」"
            "这类解说腔；也别写总结式评价，直接落到具体画面、台词或情绪，像在评论区随手打的一句话。\n")
    if extra:
        txt += "\n" + extra.strip() + "\n"
    content = []
    content.append({"type": "text", "text": txt
                    + f"\n\n候选一共 {len(cards)} 条，全部比完再选。"
                    + "\n候选列表（每条标题下面紧跟它的封面，别把封面和标题错配）："})
    for i, card in enumerate(cards, 1):
        cover = covers[i - 1] if i - 1 < len(covers) else ""
        hit = card.get("kw_score") or 0
        content.append({
            "type": "text",
            "text": f"【候选 {i}】标题：{card.get('title') or '(无题)'}｜"
                    f"作者：{card.get('author_name') or card.get('author_id') or '未知'}｜"
                    f"赞：{card.get('likes') or '未知'}"
                    + (f"｜方向命中 {hit} 词" if hit else ""),
        })
        if cover:
            content.append({"type": "image_url",
                            "image_url": {"url": cover, "detail": "low"}})
    return content


def _parse_obj(text: str) -> dict:
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.S)
        if not m:
            return {}
        try:
            return json.loads(m.group(0))
        except Exception:
            return {}


def _providers(cfg: dict) -> list[tuple[str, dict, bool]]:
    """返回 [(显示名, 线路配置, 是否主线路)]。主线路 = cfg["llm"]，备用 = cfg["llm_fallback"]。"""
    out = [("豆包", cfg["llm"], True)]
    fb = cfg.get("llm_fallback") or {}
    if fb.get("enabled"):
        out.append((str(fb.get("label") or "备用"), fb, False))
    return out


def _provider_key(cfg: dict, p: dict, primary: bool) -> str:
    if primary:
        return llm_key(cfg)
    key = (p.get("api_key") or "").strip()
    if key:
        return key
    return read_key_from_file(resolve_path(p.get("key_file", "")),
                              p.get("key_label", ""))


def _strip_images(content: list[dict]) -> list[dict]:
    return [c for c in content if c.get("type") != "image_url"]


def _call_one(cfg: dict, p: dict, key: str, content: list[dict],
              n_cards: int, require_one: bool) -> tuple[int, str, dict]:
    """打一条线路。成功返回 (下标, 评论, usage)，失败抛 RuntimeError。"""
    if p.get("strip_images"):
        content = _strip_images(content)
    payload = {
        "model": p["model"],
        "messages": [{"role": "system", "content": SYSTEM_HINT},
                     {"role": "user", "content": content}],
        "temperature": float(p.get("temperature", 0.8)),
        "max_tokens": int(p.get("max_tokens", 220)),
        "stream": False,
    }
    if p.get("thinking") is False:
        payload["thinking"] = {"type": "disabled"}

    url = p["base_url"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    last = ""
    for attempt in range(3):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=int(p.get("timeout", 90)))
            if r.status_code != 200:
                last = f"HTTP {r.status_code}: {r.text[:200]}"
                if r.status_code in (429, 500, 502, 503):
                    # 额度用尽（SetLimitExceeded / usage limit）重试也没用，直接放弃，别白等 60 秒
                    low = (r.text or "").lower()
                    if ("setlimitexceeded" in low or "usage limit" in low or "has reached" in low
                            or "余额不足" in (r.text or "") or "无可用资源包" in (r.text or "")):
                        break
                    time.sleep(10 * (attempt + 1))
                    continue
                break
            data = r.json()
            usage = data.get("usage") or {}
            budget.record(usage)
            raw = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
            obj = _parse_obj(raw)
            if not obj:
                last = "模型没吐 JSON：" + raw[:120]
                break
            if obj.get("interesting") is False:
                if require_one:
                    idx = 0
                else:
                    return -1, "", usage
            else:
                idx = int(obj.get("pick") or 0) - 1
            if idx < 0 and require_one:
                idx = 0                     # 强制模式下不允许整轮跳过
            if idx < 0:
                return -1, "", usage
            idx = max(0, min(idx, n_cards - 1))
            comment = str(obj.get("comment") or "").strip().strip('"“”')
            if not comment:
                last = "评论为空：" + raw[:120]
                break
            return idx, comment, usage
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(3 * (attempt + 1))

    raise RuntimeError(last)


ROBOTIC_WORDS = ("这个视频", "这段画面", "看起来很", "让人", "温馨", "感动", "治愈", "适合", "场景", "构图", "氛围")


def _robotic(text: str) -> bool:
    return any(w in (text or "") for w in ROBOTIC_WORDS)


def _rewrite_robotic(cfg: dict, p: dict, key: str, cards: list[dict], covers: list[str],
                     recent: list[str] | None, require_one: bool, bad: str) -> tuple[str, dict]:
    """备用线路容易写成“解说腔”，命中就带着明确要求再要一条。"""
    extra = (f"上一版你写的是「{bad}」，太像 AI 总结了。重写一条：大肥鱼第一人称，短、损一点、像随手打字；"
             f"不许出现「让人/温馨/感动/适合…的场景/这个视频」，不要复述标题。只输出 JSON。")
    content = build_content(cfg, cards, covers, recent, require_one=require_one, extra=extra)
    try:
        _i, c2, u2 = _call_one(cfg, p, key, content, len(cards), require_one)
    except Exception:
        return bad, {}
    if c2 and not _robotic(c2):
        return c2, u2
    return bad, {}


def pick_and_comment(cfg: dict, cards: list[dict], covers: list[str],
                     recent: list[str] | None = None,
                     require_one: bool = False) -> tuple[int, str, dict]:
    """返回 (选中的下标(0基，-1 表示没兴趣), 评论, usage)。

    先走主线路（豆包），失败（额度用尽/限流/超时）自动切备用线路（智谱）。
    require_one=True 时提示词强制必选一条，用于“每轮必须发一条评论”。
    """
    content = build_content(cfg, cards, covers, recent, require_one=require_one)
    est = 900 + 320 * len(cards)      # 俯视估：每条含一张低清封面约 200~300 token
    if not budget.can_spend(cfg, est):
        raise RuntimeError(f"今日 token 预算到线：{budget.digest(cfg)}")

    errs: list[str] = []
    fb_line = None
    for name, p, primary in _providers(cfg):
        key = _provider_key(cfg, p, primary)
        if not key:
            errs.append(f"{name}：没找到 Key")
            continue
        if not primary:
            fb_line = (name, p, key)
        try:
            idx, comment, usage = _call_one(cfg, p, key, content, len(cards), require_one)
            usage = dict(usage or {})
            usage["provider"] = name
            if errs:
                # 主线路挂过，把原因带回去给日志看
                usage["fallback_from"] = errs[0].split("：")[0]
            if not primary and _robotic(comment):
                comment, u2 = _rewrite_robotic(cfg, p, key, cards, covers, recent, require_one, comment)
                usage["total_tokens"] = int(usage.get("total_tokens") or 0) + int((u2 or {}).get("total_tokens") or 0)
                usage["rewritten"] = True
            return idx, comment, usage
        except Exception as e:
            errs.append(f"{name}：{e}")

    # 都挂了：免费模型偶发限流，歇一下把备用线路再打一次
    if fb_line:
        name, p, key = fb_line
        time.sleep(20)
        try:
            idx, comment, usage = _call_one(cfg, p, key, content, len(cards), require_one)
            usage = dict(usage or {})
            usage["provider"] = name
            usage["fallback_from"] = "豆包"
            usage["retried"] = True
            return idx, comment, usage
        except Exception as e:
            errs.append(f"{name}(重试)：{e}")

    raise RuntimeError("模型调用失败：" + " ｜ ".join(errs))
