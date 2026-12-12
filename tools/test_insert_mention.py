"""直接调 _insert_mention，并把每次读到的候选卡片打出来。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))
NAME = sys.argv[1] if len(sys.argv) > 1 else "江川川🐟🎸"

with DouyinSession(CFG, headless=False) as dy:
    page = dy.page
    dy.open_video("7699427034216707658")
    for _ in range(4):
        page.mouse.wheel(0, 800)
        time.sleep(1.1)
    if not page.locator(".public-DraftEditor-content").count():
        try:
            hint = page.get_by_text("留下你的精彩评论", exact=False)
            if hint.count():
                hint.first.click(); time.sleep(2)
        except Exception:
            pass
    editor = page.locator(".public-DraftEditor-content").first
    editor.click()
    time.sleep(0.9)
    page.keyboard.press("End")
    time.sleep(0.5)

    orig = dy._mention_cards

    def wrapped():
        cards = orig()
        print("  读到卡片:", [c["t"] for c in cards][:6], flush=True)
        return cards

    dy._mention_cards = wrapped
    ok = dy._insert_mention(NAME)
    print("insert ->", ok, "spans:", dy._mention_spans(), flush=True)
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-direct.png")
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace")
