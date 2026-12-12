"""在登录态下打开视频页，抓 comment/list 接口并截图（用于核对评论是否在线）。"""
import json
import re
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\DeepSeek\third_party\dafeiyu-douyin\profile"
VID = sys.argv[1]
TEXT = sys.argv[2]
SHOT = sys.argv[3] if len(sys.argv) > 3 else r"E:\AI\DeepSeek\third_party\dafeiyu-douyin\logs\check-live.png"

hits = []


def on_resp(r):
    if "/aweme/v1/web/comment/list/" not in r.url:
        return
    try:
        data = r.json()
    except Exception:
        return
    for c in data.get("comments") or []:
        txt = c.get("text") or ""
        if TEXT[:8] in txt:
            hits.append({"nick": (c.get("user") or {}).get("nickname"),
                         "text": txt[:70], "cid": c.get("cid"),
                         "status": c.get("status"),
                         "create_time": c.get("create_time")})


with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel="chrome", slow_mo=50,
        viewport={"width": 1440, "height": 900}, locale="zh-CN")
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.on("response", on_resp)
    page.goto(f"https://www.douyin.com/video/{VID}", wait_until="load", timeout=60000)
    time.sleep(9)
    for nm in ("取消", "我知道了", "以后再说"):
        try:
            b = page.get_by_text(nm, exact=True)
            if b.count():
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    # 评论区：抖音网页版视频页右侧本来就是评论列，先把页面往下滚几屏让评论懒加载
    for _ in range(6):
        page.mouse.move(1200, 500)
        page.mouse.wheel(0, 900)
        time.sleep(2)
    time.sleep(3)
    body = page.inner_text("body")
    info = {
        "body_len": len(body),
        "login_wall": bool("扫码登录" in body or "登录后" in body),
        "all_comment_marker": "全部评论" in body,
        "text_visible": TEXT[:10] in body,
        "comment_count_line": re.findall(r"全部评论\s*([0-9.]+万?)", body)[:2],
        "hits": hits,
    }
    page.screenshot(path=SHOT)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    ctx.close()
