"""在页面内直接请求 comment/list，试试能不能翻页找到自己的评论。"""
import json
import sys
import time

from patchright.sync_api import sync_playwright

PROFILE = r"E:\AI\DeepSeek\third_party\dafeiyu-douyin\profile"
VID = sys.argv[1]
NEEDLE = sys.argv[2]

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=PROFILE, headless=False, channel="chrome", slow_mo=40,
        viewport={"width": 1440, "height": 900}, locale="zh-CN")
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(f"https://www.douyin.com/video/{VID}", wait_until="load", timeout=60000)
    time.sleep(7)
    out = page.evaluate("""async ({vid}) => {
      const base = '/aweme/v1/web/comment/list/?aweme_id=' + vid +
        '&cursor=0&count=20&item_type=0&aid=6383&app_name=douyin_web&device_platform=webapp';
      try {
        const r = await fetch(base, {headers: {'accept': 'application/json'}});
        const j = await r.json();
        return {status: r.status, total: j.total, n: (j.comments||[]).length,
                texts: (j.comments||[]).slice(0,5).map(c => (c.text||'').slice(0,20)),
                has_more: j.has_more, status_code: j.status_code};
      } catch (e) { return {error: String(e)}; }
    }""", {"vid": VID})
    print(json.dumps(out, ensure_ascii=False, indent=2))
    ctx.close()
