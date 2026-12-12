"""看视频页右侧「评论数」和 comment/list 返回的 total，判断评论是否真的落在服务器上。"""
import json
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\dafeiyu-douyin\profile"
VID = sys.argv[1]
SHOT = sys.argv[2] if len(sys.argv) > 2 else r"E:\AI\dafeiyu-douyin\logs\count-check.png"

infos = []


def on_resp(r):
    if "/aweme/v1/web/comment/list/" not in r.url:
        return
    try:
        d = r.json()
        infos.append({"total": d.get("total"), "cursor": d.get("cursor"),
                      "n": len(d.get("comments") or []), "has_more": d.get("has_more")})
    except Exception:
        pass


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel="chrome", slow_mo=50,
        viewport={"width": 1440, "height": 900}, locale="zh-CN")
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("response", on_resp)
    page.goto(f"https://www.douyin.com/video/{VID}", wait_until="load", timeout=60000)
    time.sleep(8)
    for nm in ("取消", "我知道了"):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    # 直接找右侧那一列的评论数（评论图标下面的数字）
    nums = page.evaluate("""() => {
      const out = {};
      const W = innerWidth;
      const els = [...document.querySelectorAll('div,span')].filter(e => !e.childElementCount);
      for (const e of els) {
        const t = (e.innerText || '').trim();
        if (!/^(\\d+(?:\\.\\d+)?(?:万|亿)?)$/.test(t)) continue;
        const r = e.getBoundingClientRect();
        if (r.width === 0) continue;
        if (r.left < W * 0.80) continue;
        const key = Math.round(r.top / 10) * 10;
        (out[key] = out[key] || []).push(t);
      }
      return out;
    }""")
    page.screenshot(path=SHOT)
    print(json.dumps({"right_rail_numbers": nums, "comment_list": infos}, ensure_ascii=False, indent=2))
    ctx.close()
