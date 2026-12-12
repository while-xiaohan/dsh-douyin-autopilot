"""实验：清空编辑器后，@ 弹层还会不会出来。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))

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
    ed = page.locator(".public-DraftEditor-content").first
    ed.click(); time.sleep(0.7)
    print("初始焦点 editor 文本:", repr(dy._editor_text()), flush=True)

    # 1) 先清空（模拟 _clear_editor）
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace"); time.sleep(0.3)
    page.keyboard.press("Control+A"); page.keyboard.press("Backspace"); time.sleep(0.3)
    print("清空后:", repr(dy._editor_text()), flush=True)

    ed.click(); time.sleep(0.5)
    page.keyboard.press("End"); time.sleep(0.4)
    page.keyboard.type("@", delay=150)
    time.sleep(1.8)
    print("清空后输入@ -> 卡片:", [c["t"] for c in dy._mention_cards()][:5], flush=True)

    # 2) 清空后再点一下 editor 再输入
    dy._clear_editor()
    ed.click(); time.sleep(0.6)
    page.keyboard.type(" ", delay=80); time.sleep(0.3)
    page.keyboard.type("@", delay=150)
    time.sleep(1.8)
    print("空格+@ -> 卡片:", [c["t"] for c in dy._mention_cards()][:5], flush=True)

    # 3) 直接 type @ 名字
    page.keyboard.type("不乐乐", delay=100)
    time.sleep(2.2)
    print("名字后卡片:", [c["t"] for c in dy._mention_cards()][:8], flush=True)
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-clear-test.png")
    dy._clear_editor()
