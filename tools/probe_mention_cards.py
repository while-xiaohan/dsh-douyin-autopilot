"""看看输入 @江川川 时弹层里到底有哪些候选卡片（昵称原文）。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))
VID = sys.argv[1] if len(sys.argv) > 1 else "7699427034216707658"
KEY = sys.argv[2] if len(sys.argv) > 2 else "江川川"

with DouyinSession(CFG, headless=False) as dy:
    page = dy.page
    dy.open_video(VID)
    for _ in range(4):
        page.mouse.wheel(0, 800)
        time.sleep(1.2)
    if not page.locator(".public-DraftEditor-content").count():
        try:
            hint = page.get_by_text("留下你的精彩评论", exact=False)
            if hint.count():
                hint.first.click(); time.sleep(2)
        except Exception:
            pass
    if not page.locator(".public-DraftEditor-content").count():
        print("评论框没挂载")
        raise SystemExit(1)
    page.locator(".public-DraftEditor-content").first.click()
    time.sleep(0.7)
    page.keyboard.type("@" + KEY, delay=120)
    time.sleep(3.0)
    cards = dy._mention_cards()
    print(json.dumps([c["t"] for c in cards], ensure_ascii=False, indent=2))
    print("spans:", dy._mention_spans())
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-cards.png")
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace")
    time.sleep(0.4)
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace")
