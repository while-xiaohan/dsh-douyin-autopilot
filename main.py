"""大肥鱼刷抖音：打开推荐视频 → 看图挑一条 → 在评论区留言（可 @ 你）。

一次运行 = 刷一轮、评一条，然后退出。两小时一次的节奏交给计划任务。
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import json
import os
import random
import re
import sys
import time

from dafeiyu import budget, llm
from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import DRAFT_PATH, LOG_DIR, STATE_DIR, ensure_dirs, load_config

STATE_PATH = STATE_DIR / "state.json"
LOCK_PATH = STATE_DIR / "run.lock"
PEOPLE_PATH = STATE_DIR / "people.json"

MANUAL_FLOOR_MIN = 3       # 手动「真发」的硬底线：3 分钟内不许再发（后台仍按 min_gap_minutes 走）


def pid_alive(pid: int) -> bool:
    """Windows 上查进程活着没有（不碰 os.kill）。"""
    if not pid:
        return False
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong(0)
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259          # STILL_ACTIVE
    except Exception:
        return False


def lock_is_alive(max_age_min: int = 180) -> bool:
    """同一时间只允许一个实例（定时任务和手动/管理台容易撞同一个 Chrome profile）。

    先看进程还在不在（pid 写在锁里）；一轮要等间隔/补发时可以跑半小时以上，
    只按时间判断会把正在跑的那一轮当成死锁，于是起第二个实例抢 Chrome。
    """
    if not LOCK_PATH.exists():
        return False
    pid, age = 0, 999
    try:
        info = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
        pid = int(info.get("pid") or 0)
        started = dt.datetime.fromisoformat(info["start"])
        age = (dt.datetime.now() - started).total_seconds() / 60
    except Exception:
        pass
    if pid and pid_alive(pid) and age <= max_age_min:
        return True
    if age > max_age_min:
        try:
            LOCK_PATH.unlink()
        except Exception:
            pass
        return False
    if pid:
        # 锁里写了 pid 但进程已经没了：上一轮崩了，直接接管
        try:
            LOCK_PATH.unlink()
        except Exception:
            pass
        return False
    return True


def take_lock() -> None:
    LOCK_PATH.write_text(json.dumps({"pid": os.getpid(),
                                     "start": dt.datetime.now().isoformat(timespec="seconds")},
                                    ensure_ascii=False), encoding="utf-8")


def drop_lock() -> None:
    try:
        LOCK_PATH.unlink()
    except Exception:
        pass


def log(msg: str) -> None:
    line = f"[{dt.datetime.now():%H:%M:%S}] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    with open(LOG_DIR / f"run-{dt.date.today().isoformat()}.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"commented": {}, "seen": {}, "last_run": ""}


def load_people() -> list[dict]:
    if PEOPLE_PATH.exists():
        try:
            data = json.loads(PEOPLE_PATH.read_text(encoding="utf-8"))
            return [x for x in (data.get("items") or [])
                    if x.get("douyin_id") or x.get("name")]
        except Exception:
            pass
    return []


def normalize_name(s: str) -> str:
    """昵称匹配忽略空格、@、标点和 emoji；抖音号按原样不处理。"""
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", str(s or "").casefold())


def person_identities(people: list[dict]) -> tuple[set[str], set[str]]:
    ids = {str(p.get("douyin_id") or "").strip().lower() for p in people if p.get("douyin_id")}
    names = {normalize_name(p.get("name") or "") for p in people if p.get("name")}
    names.discard("")
    return ids, names


def is_person_video(card: dict, ids: set[str], names: set[str]) -> bool:
    author_id = str(card.get("author_id") or "").strip().lower()
    if author_id and author_id in ids:
        return True
    author_name = normalize_name(card.get("author_name") or "")
    return bool(author_name and author_name in names)


def resolve_mentions(raw: str, people: list[dict]) -> tuple[list[str], list[str]]:
    """把“@谁”配置拆成多个人；抖音号能从名单映射到昵称才 @，否则不硬打数字。"""
    id_names = {str(p.get("douyin_id") or "").strip().lower(): str(p.get("name") or "").strip()
                for p in people if p.get("douyin_id")}
    targets: list[str] = []
    unresolved: list[str] = []
    for token in re.split(r"[,，、;；\n]+", str(raw or "")):
        token = token.strip().lstrip("@").strip()
        if not token:
            continue
        if "=" in token:
            left, right = token.split("=", 1)
            name = right.strip() or left.strip()
        elif token.isdigit():
            name = id_names.get(token, "").strip()
            if name == token:
                name = ""
        else:
            name = token
        if not name:
            unresolved.append(token)
            continue
        if name not in targets:
            targets.append(name)
    return targets, unresolved


def last_comment_time(st: dict) -> dt.datetime | None:
    raw = st.get("last_comment_ts")
    if raw:
        try:
            return dt.datetime.fromisoformat(raw)
        except Exception:
            pass
    times = []
    for v in (st.get("commented") or {}).values():
        try:
            times.append(dt.datetime.fromisoformat(str(v.get("ts"))))
        except Exception:
            pass
    return max(times) if times else None


def wait_for_gap(cfg: dict, st: dict, args, sleep=None, wait: bool = True) -> bool:
    """发评间隔不够时先睡到够；返回 True 表示这一轮直接跳过。

    - min_gap_minutes：两条评论之间的最小间隔（分钟）
    - gap_wait_max_minutes：单轮最多愿意为此等待多久，超过就直接跳过（默认 30 分钟）
    - dry_run / force 不参与间隔限制
    - wait=False 只做预检（不从这睡），用来把等待挪到「发之前」，让扫视频的时间也算进间隔
    """
    ccfg = cfg.get("comment") or {}
    gap_min = int(ccfg.get("min_gap_minutes", 0) or 0)
    gap_wait_max = int(ccfg.get("gap_wait_max_minutes", 30) or 0)
    if not gap_min or getattr(args, "dry_run", False) or getattr(args, "force", False):
        return False
    last_dt = last_comment_time(st)
    if not last_dt:
        return False
    elapsed = (dt.datetime.now() - last_dt).total_seconds() / 60
    remain = gap_min - elapsed
    if remain <= 0:
        return False
    if gap_wait_max and remain > gap_wait_max:
        log(f"距离上一条评论只有 {elapsed:.0f} 分钟，还要等 {remain:.0f} 分钟才够 {gap_min} 分钟，"
            f"超过本轮最多等待 {gap_wait_max} 分钟，本轮跳过（防风控）")
        return True
    if not wait:
        log(f"距离上一条评论 {elapsed:.0f} 分钟，还差 {remain:.1f} 分钟才够 {gap_min} 分钟；"
            f"先扫视频，发之前再补这段间隔")
        return False
    log(f"距离上一条评论 {elapsed:.0f} 分钟，不足 {gap_min} 分钟，等 {remain:.1f} 分钟补足后再发")
    sleep_fn = sleep or time.sleep
    left = int(remain * 60) + 5
    while left > 0:
        step = min(60, left)
        sleep_fn(step)
        left -= step
        if left > 0:
            log(f"  还在补间隔：约剩 {left // 60 + 1} 分钟")
    log("间隔已补足，继续本轮")
    return False


def prune_seen(st: dict, days: int = 2) -> None:
    """seen 只挡两天，否则高门槛下候选池会被自己耗干。"""
    cut = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    st["seen"] = {k: v for k, v in (st.get("seen") or {}).items() if str(v) >= cut}


def save_state(st: dict) -> None:
    STATE_PATH.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def today_count(st: dict) -> int:
    today = dt.date.today().isoformat()
    return sum(1 for v in st["commented"].values() if str(v.get("ts", "")).startswith(today))


def parse_likes(s: str) -> int:
    s = (s or "").strip()
    if not s:
        return 0
    try:
        if s.endswith("亿"):
            return int(float(s[:-1]) * 100000000)
        if s.endswith("万"):
            return int(float(s[:-1]) * 10000)
        if s.endswith("w") or s.endswith("W"):
            return int(float(s[:-1]) * 10000)
        return int(s)
    except Exception:
        return 0


def split_keywords(s: str) -> list[str]:
    """把「游戏,整活、萌宠 数码」这种写法拆成关键词列表（中英文逗号/顿号/空格都认）。"""
    import re
    return [k.strip().lower() for k in re.split(r"[,，、;；\s]+", s or "") if k.strip()]


def keyword_hit(title: str, kws: list[str]) -> bool:
    t = (title or "").lower()
    return any(k in t for k in kws)


def similar_to_recent(comment: str, recent: list[str], ratio: float = 0.62) -> bool:
    """查重：整体相似度高，或结尾 4 个字撞了（最容易被判刷评的就是同一句口头禅）。"""
    import difflib
    c = (comment or "").strip()
    if len(c) < 6:
        return False
    for r in recent:
        r = (r or "").strip()
        if not r:
            continue
        if difflib.SequenceMatcher(None, c, r).ratio() >= ratio:
            return True
        if len(c) >= 6 and len(r) >= 6 and c[-4:] == r[-4:]:
            return True
    return False


def select_candidates(cards: list[dict], st: dict, cfg: dict,
                     people: list[dict]) -> tuple[list[dict], int]:
    """在首页批量拿到的卡片里本地筛：点赞门槛、关键词、已看过、名单。"""
    feed = cfg["feed"]
    fcfg = cfg.get("filter") or {}
    min_likes = int(feed.get("min_likes", 0))
    kw_in = split_keywords(fcfg.get("include_keywords", ""))
    kw_out = split_keywords(fcfg.get("exclude_keywords", ""))
    people_ids, people_names = person_identities(people)
    only_people = bool(feed.get("only_people")) and bool(people_ids or people_names)
    fresh, dropped_kw = [], 0
    for c in cards:
        if c["id"] in (st.get("commented") or {}) or c["id"] in (st.get("seen") or {}):
            continue
        title = c.get("title") or ""
        if kw_out and keyword_hit(title, kw_out):
            dropped_kw += 1
            continue
        if kw_in and not keyword_hit(title, kw_in):
            dropped_kw += 1
            continue
        if (c.get("digg") or parse_likes(c.get("likes", ""))) < min_likes:
            continue
        if only_people and not is_person_video(c, people_ids, people_names):
            continue
        # 命中几个方向的词，交给模型参考（本地算，0 token）
        c["kw_score"] = sum(1 for k in kw_in if k in title.lower())
        fresh.append(c)
    # 名单里的人优先，其次方向命中多的，最后点赞高的
    fresh.sort(key=lambda c: (
        bool(people_ids or people_names) and is_person_video(c, people_ids, people_names),
        c.get("kw_score", 0),
        c.get("digg") or parse_likes(c.get("likes", "")),
    ), reverse=True)
    return fresh, dropped_kw


def local_fallback(cards: list[dict]) -> tuple[int, str]:
    """模型不可用时的本地兜底：卡片已按「名单 > 关键词命中 > 点赞」排好序，取第一条。

    cards 为空时返回 (0, "")，由调用方再兜。
    """
    if not cards:
        return 0, ""
    title = re.sub(r"[#＃].*$", "", str(cards[0].get("title") or ""))
    title = re.sub(r"@\S+", "", title)
    title = re.sub(r"\s+", " ", title).strip(" ，。,-《》")
    if not title:
        title = "这个视频"
    return 0, f"{title[:14]}，这条有点东西"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只挑和写，不发")
    ap.add_argument("--force", action="store_true", help="手动强发：忽略最短发评间隔（后台定时仍保留间隔）")
    ap.add_argument("--seed", default="", help="指定起始视频 id")
    args = ap.parse_args()

    ensure_dirs()
    if lock_is_alive():
        log("已有一轮在跑（Chrome 会被抢），本次直接退出")
        return 0
    take_lock()
    try:
        return run_once(args)
    finally:
        drop_lock()


def run_once(args) -> int:
    cfg = load_config()
    st = load_state()
    prune_seen(st)
    log("预算：" + budget.digest(cfg))

    share_mode = str((cfg.get("share") or {}).get("mode") or "comment").strip().lower()
    if share_mode not in ("comment", "forward"):
        share_mode = "comment"

    limit = int(cfg["comment"]["daily_limit"])
    if share_mode == "forward":
        limit = int((cfg.get("share") or {}).get("daily_limit") or limit)
    used = today_count(st)
    if used >= limit and not args.dry_run:
        log(f"今天已经评了 {used}/{limit} 条，收手")
        return 0

    # 手动「真发」有 3 分钟硬底线：点得太快直接不发，并告诉还要等多久
    if getattr(args, "force", False) and not args.dry_run:
        last_dt = last_comment_time(st)
        if last_dt:
            elapsed = (dt.datetime.now() - last_dt).total_seconds() / 60
            if elapsed < MANUAL_FLOOR_MIN:
                allow_at = (last_dt + dt.timedelta(minutes=MANUAL_FLOOR_MIN)).strftime("%H:%M")
                log(f"手动硬底线 {MANUAL_FLOOR_MIN} 分钟：上一条 {elapsed:.1f} 分钟前刚发（{last_dt:%H:%M}），"
                    f"还要等 {MANUAL_FLOOR_MIN - elapsed:.1f} 分钟，{allow_at} 之后才能再发。本轮不跑")
                return 0

    # 最短发评间隔：防止手动点一次、后台又跑一次，几分钟内连发被判机器刷评
    # 这里只预检（等待挪到「发之前」，扫视频那 10 分钟也算进间隔），超过上限才整轮跳过
    if wait_for_gap(cfg, st, args, wait=False):
        return 0

    # 上次发评失败后冷却，别马上再开视频猛点
    # 手动点「立即发一轮」时用户明确要求现在就发，跳过这段冷却（3 分钟硬底线仍在生效）
    fail_gap = int((cfg.get("risk") or {}).get("retry_after_fail_minutes", 0) or 0)
    forced = bool(getattr(args, "force", False))
    try:
        last_fail = dt.datetime.fromisoformat(str(st.get("last_fail_ts") or ""))
        if fail_gap and not args.dry_run and not forced and (dt.datetime.now() - last_fail).total_seconds() < fail_gap * 60:
            log(f"上次发评失败还不到 {fail_gap} 分钟，先冷却，本轮不评")
            return 0
    except Exception:
        pass

    feed = cfg["feed"]
    fcfg = cfg.get("filter") or {}
    min_likes = int(feed.get("min_likes", 0))
    max_candidates = int(feed.get("max_candidates", 6))
    # 不要只拿到 1 条就交给 AI（没有比较空间）；多扫几条再选，最多 max_candidates 条
    target_candidates = min(max_candidates, max(1, int(feed.get("min_candidates", 2))))
    people = [p for p in load_people() if p.get("enabled", True) is not False]
    people_ids, people_names = person_identities(people)
    if people_ids or people_names:
        log(f"名单里有 {len(people)} 人/{len(people_ids)} 个抖音号" +
            ("（只看名单，昵称按抖音显示名匹配）" if feed.get("only_people") else "（优先，昵称按抖音显示名匹配）"))

    # 只刷用户选的那一个来源：home=抖音推荐流，jingxuan=抖音精选；默认抖音推荐
    source_mode = "jingxuan" if str(feed.get("source") or "home").lower() == "jingxuan" else "home"
    # 一轮只受时间预算约束：没凑够候选就一直刷，最多 max_minutes 分钟。
    # max_refresh 只保留在旧配置里兼容，不再作为页数上限（否则刷得快时会提前收手）。
    max_minutes = max(1.0, float(feed.get("max_minutes", 10) or 10))
    search_deadline = time.monotonic() + max_minutes * 60
    scrolls = max(2, int(feed.get("scroll_per_refresh", 8)))
    all_cards: dict[str, dict] = {}
    fresh: list[dict] = []
    dropped_kw = 0
    attempts = 0

    with DouyinSession(cfg) as dy:
        if not dy.logged_in():
            log("没有登录态，先跑 login.py 扫码")
            return 2

        sources = [source_mode]
        for source in sources:
            while time.monotonic() < search_deadline:
                attempts += 1
                label = "抖音推荐" if source == "home" else "抖音精选"
                remain = max(0, int(search_deadline - time.monotonic()))
                log(f"{label}第 {attempts} 轮批量扫（滑 {scrolls} 屏，剩余约 {remain // 60} 分 {remain % 60} 秒）")
                batch = dy.collect_home_feed(scrolls=scrolls, source=source)
                for c in batch:
                    all_cards.setdefault(c["id"], c)
                log(f"这一页刷到 {len(batch)} 条，累计 {len(all_cards)} 条")

                fresh, dropped_kw = select_candidates(list(all_cards.values()), st, cfg, people)
                fresh = fresh[:max_candidates]
                st["last_filter"] = {
                    "cards": len(all_cards), "kw_dropped": dropped_kw,
                    "candidates": len(fresh), "attempts": attempts,
                    "text_chars": len(str(fcfg.get("text") or "").strip()),
                }
                if len(fresh) >= target_candidates:
                    log(f"达标候选 {len(fresh)} 条（目标 {target_candidates}），停止刷新")
                    break
                if fresh:
                    log(f"达标候选 {len(fresh)} 条，不够 {target_candidates} 条，继续刷新比一比")
                else:
                    log(f"这一页没有点赞 {min_likes} 以上的新视频，刷新{label}继续找")
                remain = search_deadline - time.monotonic()
                if remain <= 0:
                    log(f"单轮找满 {max_minutes:g} 分钟，停止刷新")
                    break
                time.sleep(min(random.uniform(5.0, 9.0), remain))
            if len(fresh) >= target_candidates:
                break

        if not all_cards:
            log("首页接口一条都没拿到，改走视频页侧栏兜底（这条会慢一些）")
            seed = args.seed or random.choice(feed.get("seed_videos") or ["7691920653004067493"])
            cards = dy.harvest(seed, hops=1, scroll=2)
            for c in cards:
                all_cards.setdefault(c["id"], c)
            fresh, dropped_kw = select_candidates(list(all_cards.values()), st, cfg, people)
            fresh = fresh[:max_candidates]
            log(f"侧栏兜底拿到 {len(all_cards)} 条，候选 {len(fresh)} 条")

        # 用户要求“每轮必须找到一条评论”：刷新完仍没有，就保底选当前最高赞的未看过视频
        if not fresh and feed.get("last_resort_top", True) and all_cards:
            unseen = [c for c in all_cards.values()
                      if c["id"] not in (st.get("commented") or {}) and c["id"] not in (st.get("seen") or {})]
            if feed.get("only_people") and (people_ids or people_names):
                unseen = [c for c in unseen if is_person_video(c, people_ids, people_names)]
            if unseen:
                top = max(unseen, key=lambda c: c.get("digg") or parse_likes(c.get("likes", "")))
                fresh = [top]
                log(f"刷新完仍没有 {min_likes} 赞以上的，保底选当前最高赞：{top['likes']} {top['title'][:20]}")

        if not fresh:
            top = sorted(all_cards.values(),
                         key=lambda c: c.get("digg") or parse_likes(c.get("likes", "")), reverse=True)[:3]
            log("刷到的最高赞：" + "；".join(f"{c.get('likes')} {c.get('title', '')[:18]}" for c in top))
            log("这一轮确实找不到可评的新视频（没有未看过的卡片）")
            st["last_run"] = dt.datetime.now().isoformat(timespec="seconds")
            save_state(st)
            return 0

        log("候选：")
        for i, c in enumerate(fresh, 1):
            log(f"  {i}. {c['title'][:44]} 赞{c['likes']}"
                + (f"（名单：{c.get('author_name') or c.get('author_id')}）"
                   if is_person_video(c, people_ids, people_names) else ""))

        covers = [dy.cover_data_url(c["cover"]) for c in fresh]
        log(f"封面取到 {sum(1 for x in covers if x)}/{len(covers)} 张")

        recent = [v.get("text", "") for k, v in sorted(st["commented"].items(),
                   key=lambda kv: str(kv[1].get("ts", "")))[-8:]]
        require_one = bool(cfg["comment"].get("require_one", True))
        llm_down = False
        try:
            idx, comment, usage = llm.pick_and_comment(
                cfg, fresh, covers, recent, require_one=require_one)
            log(f"本次 {'备用线路 ' if usage.get('fallback_from') else ''}{usage.get('provider') or ''} "
                f"{usage.get('total_tokens', 0)} tokens"
                f"（输入 {usage.get('prompt_tokens', 0)} / 输出 {usage.get('completion_tokens', 0)}）")
        except Exception as e:
            log(f"模型失败：{e}")
            if args.dry_run:
                return 3
            # 模型不可用（额度用完/限流/断网）不能让整轮白跑，否则"点了没反应"：
            # 用本地已排好的顺序（名单 > 关键词命中 > 点赞）取第一条 + 贴标题的短评
            llm_down = True
            idx, comment = local_fallback(fresh)
            log(f"模型不可用，改用本地兜底：第 {idx + 1} 条 → {comment}")

        # 模型偶尔还是返回 0；强制模式用“只给第一条”再问一次，保证本轮有结论
        if (idx < 0 or not comment) and require_one:
            log("模型没给结果，用最高赞这一条强制重试")
            try:
                idx, comment, usage = llm.pick_and_comment(
                    cfg, fresh[:1], covers[:1], recent, require_one=True)
                log(f"强制重试 {usage.get('total_tokens', 0)} tokens")
            except Exception as e:
                log(f"强制重试失败：{e}")

        if idx < 0 or not comment:
            if not require_one:
                log("它自己没看上这一批，不评，等下一轮")
                for c in fresh:
                    st["seen"][c["id"]] = dt.datetime.now().isoformat(timespec="seconds")
                st["last_run"] = dt.datetime.now().isoformat(timespec="seconds")
                save_state(st)
                return 0
            # 最后兜底：模型两次都没吐评论，用最高赞 + 一句贴标题的短评，保证不断更
            idx = 0
            title = (fresh[0].get("title") or "这个视频").strip()
            comment = f"{title[:12]}，这条有点东西"
            log("模型两次没给评论，使用兜底短评")

        # 跟最近评论太像 → 重写一次；仍像也不整轮跳过，改成用重写结果
        if similar_to_recent(comment, recent) and not llm_down:
            log("跟最近的评论太像，重写一次：" + comment)
            try:
                idx2, c2, u2 = llm.pick_and_comment(
                    cfg, fresh, covers, recent + [comment], require_one=require_one)
                log(f"重写 {u2.get('total_tokens', 0)} tokens → {c2}")
                if c2:
                    idx, comment = idx2, c2
            except Exception as e:
                log(f"重写失败：{e}")

        idx = max(0, min(idx, len(fresh) - 1))
        target = fresh[idx]
        log(f"目标：{target['title'][:44]} 赞{target['likes']}")
        log(f"评论：{comment}")

        DRAFT_PATH.write_text(json.dumps({"target": target, "comment": comment}, ensure_ascii=False, indent=2),
                              encoding="utf-8")

        if args.dry_run or not cfg["comment"].get("auto_post", False):
            log("dry-run / auto_post=false，只留草稿（不标记 seen，下一轮还能选它）")
            save_state(st)
            return 0

        # 评论前先在视频页停留一会儿，别打开就秒评
        risk = cfg.get("risk") or {}
        time.sleep(random.uniform(float(risk.get("dwell_min", 8)), float(risk.get("dwell_max", 15))))

        mention_cfg = str(cfg["comment"].get("mention", "") or "").strip()
        chance = float(cfg["comment"].get("mention_chance", 0.35))
        if share_mode == "forward":
            mention_cfg = str((cfg.get("share") or {}).get("targets") or "").strip() or mention_cfg
        mention_targets, unresolved = resolve_mentions(mention_cfg, people)
        if unresolved:
            log("这些 @ 没有找到可用昵称，已跳过：" + "、".join(unresolved) +
                "（抖音号请在人员名单里补昵称，或写成 抖音号=昵称）")
        mention = mention_targets if mention_targets and random.random() < chance else []
        if share_mode == "forward":
            mention = mention_targets
            log("本轮模式=转发私信：" + ("、".join(mention) if mention else "没配置好友，跳过")
                + "（不公开发评论，风控更低）")
        else:
            log("本轮" + (f"计划 @{'、'.join(mention)}" if mention else "不带 @") + "（降低固定 @ 的机器特征）")

        # 扫视频这十来分钟已经吃掉大部分间隔，发之前再补剩下的（放这儿就不会开局先白等）
        if wait_for_gap(cfg, st, args):
            log("间隔还差太多，超出单轮等待上限，本轮不发")
            save_state(st)
            return 0

        # 失败就补发：抖音会把评论在几秒内折叠/撤掉，官方判定失败后重开视频再来一次
        max_tries = int((cfg["comment"].get("post_retries", 1) or 0)) + 1
        ok, note = False, ""
        for attempt in range(1, max_tries + 1):
            dy.open_video(target["id"])
            time.sleep(random.uniform(3.0, 6.0))
            if share_mode == "forward":
                note_text = ""
                if bool((cfg.get("share") or {}).get("attach", True)):
                    note_text = str((cfg.get("share") or {}).get("note") or "").strip()
                    if note_text == "-":
                        note_text = ""
                    elif not note_text:
                        note_text = comment        # 没固定就发 AI 写的那一句
                done, note = dy.share_to_friends(mention, note=note_text)
                ok = done > 0
                log(("[OK] " if ok else "[FAIL] ")
                    + (f"第 {attempt} 次 " if attempt > 1 else "")
                    + f"转发 {done}/{len(mention)} 人 " + note
                    + (f"；附言：{note_text}" if note_text else "（不附言）"))
            else:
                ok, note = dy.post_comment(comment, mention=mention, verify_vid=target["id"])
                if mention:
                    log(f"@ 实际生效 {getattr(dy, 'last_mentions_ok', 0)}/{len(mention)} 人")
                log(("[OK] " if ok else "[FAIL] ") + (f"第 {attempt} 次 " if attempt > 1 else "") + note)
            if ok:
                break
            if attempt < max_tries:
                wait_s = random.uniform(25, 45)
                log(f"{wait_s:.0f} 秒后补发一次（第 {attempt + 1} 次）")
                time.sleep(wait_s)

        if ok:
            now = dt.datetime.now().isoformat(timespec="seconds")
            rec = {
                "ts": now, "text": comment, "likes": target["likes"],
                "url": f"https://www.douyin.com/video/{target['id']}",
                "mention": mention or "",
                "cid": getattr(dy, "last_comment_cid", "") or "",
                "mode": "forward" if share_mode == "forward" else "comment",
            }
            if share_mode == "forward":
                rec["share"] = list(getattr(dy, "last_share_names", []) or [])
            st["commented"][target["id"]] = rec
            st["last_comment_ts"] = now
            st["last_video"] = target["id"]
            st["last_run"] = now
            st["last_fail_ts"] = ""
            save_state(st)
        else:
            st["last_fail_ts"] = dt.datetime.now().isoformat(timespec="seconds")
            st["seen"][target["id"]] = dt.datetime.now().isoformat(timespec="seconds")
            st["last_run"] = dt.datetime.now().isoformat(timespec="seconds")
            save_state(st)
        log("完成：" + budget.digest(cfg))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
