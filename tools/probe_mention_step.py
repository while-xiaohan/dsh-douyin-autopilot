"""复刻 _insert_mention 的输入节奏，打印每一步弹层里的卡片。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))
VID = "7699427034216707658"
NAME = sys.argv[1] if len(sys.argv) > 1 else "江川川🐟🎸"

with DouyinSession(CFG, headless=False) as dy:
    page = dy.page
    dy.open_video(VID)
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
    page.locator(".public-DraftEditor-content").first.click()
    time.sleep(0.7)
    page.keyboard.type("@", delay=150)
    time.sleep(1.7)
    print("卡1:", [c["t"] for c in dy._mention_cards()][:8])
    key = "江川川"
    page.keyboard.type(key, delay=110)
    time.sleep(2.3)
    cards = dy._mention_cards()
    print("卡2:", [c["t"] for c in cards][:12])
    print("box:", dy._mention_box())
    print("pick:", dy._pick_card(cards, NAME))
    print("need:", repr(DouyinSession._norm_name(NAME)))
    for c in cards[:5]:
        print("  card norm:", repr(DouyinSession._norm_name(c["t"])))
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-step.png")
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace")
    time.sleep(0.3)
