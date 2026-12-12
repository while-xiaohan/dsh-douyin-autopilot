"""用插件自己的 DouyinSession 测 _insert_mentions（只输入不发送）。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")

from dafeiyu.douyin import DouyinSession

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))
VID = sys.argv[1] if len(sys.argv) > 1 else "7699427034216707658"
NAMES = sys.argv[2:] or ["不乐乐", "江川川🐟🎸"]

with DouyinSession(CFG) as dy:
    dy.open_video(VID)
    if dy.page.locator(".public-DraftEditor-content").count() == 0:
        w, h = dy._vh()
        dy.page.mouse.click(w * 0.46, h * 0.94)
        time.sleep(2.5)
        if dy.page.locator(".public-DraftEditor-content").count() == 0:
            try:
                dy.page.get_by_text("留下你的精彩评论", exact=False).first.click()
                time.sleep(2)
            except Exception:
                pass
    print("编辑器数:", dy.page.locator(".public-DraftEditor-content").count())
    if dy.page.locator(".public-DraftEditor-content").count() == 0:
        print("编辑器没挂载")
        sys.exit(0)
    dy.page.locator(".public-DraftEditor-content").first.click()
    time.sleep(0.6)
    ok = dy._insert_mentions(NAMES)
    print("mentions_ok:", ok, "/", len(NAMES))
    print("spans:", dy._mention_spans())
    print("editor:", dy._editor_text())
    dy.page.keyboard.press("Control+A")
    dy.page.keyboard.press("Backspace")
    time.sleep(0.5)

