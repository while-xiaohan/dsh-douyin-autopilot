"""实测 @ 两个人能不能选中（不发送，只插到编辑器里看 span）。"""
import json
import sys
import time

sys.path.insert(0, r"E:\AI\dafeiyu-douyin")
from dafeiyu.douyin import DouyinSession as DouyinClient

CFG = json.load(open(r"E:\AI\dafeiyu-douyin\config.json", encoding="utf-8"))
VID = sys.argv[1] if len(sys.argv) > 1 else "7699427034216707658"
NAMES = sys.argv[2:] or ["不乐乐", "江川川🐟🎸"]

with DouyinClient(CFG, headless=False) as dy:
    page = dy.page
    dy.open_video(VID)
    print("登录态:", dy.logged_in(), flush=True)
    if not page.locator(".public-DraftEditor-content").count():
        for _ in range(4):
            page.mouse.wheel(0, 800)
            time.sleep(1.2)
        w, h = dy._vh()
        page.mouse.click(w * 0.46, h * 0.94)
        time.sleep(2.5)
    if not page.locator(".public-DraftEditor-content").count():
        try:
            hint = page.get_by_text("留下你的精彩评论", exact=False)
            if hint.count():
                hint.first.click()
                time.sleep(2.0)
        except Exception:
            pass
    if not page.locator(".public-DraftEditor-content").count():
        print("评论框没挂载", flush=True)
        raise SystemExit(1)
    page.locator(".public-DraftEditor-content").first.click()
    time.sleep(0.8)
    n = dy._insert_mentions(NAMES)
    spans = dy._mention_spans()
    text = dy._editor_text()
    print(json.dumps({"requested": NAMES, "ok_count": n, "spans": spans,
                      "editor": text}, ensure_ascii=False, indent=2))
    page.screenshot(path=r"E:\AI\dafeiyu-douyin\logs\mention-test.png")
    # 清空，不发送
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    time.sleep(0.4)
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    time.sleep(0.3)
    print("cleared:", repr(dy._editor_text()), flush=True)
