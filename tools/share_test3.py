"""用评论区那颗「分享」打开面板（locator 会自动滚动到可见），再给好友点分享。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"
NAME = sys.argv[2] if len(sys.argv) > 2 else "不乐乐"

JS_POS = """(need) => {
  const out = [];
  for (const e of document.querySelectorAll('div,span,a,button')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (t !== need) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    if (r.top < 0 || r.bottom > innerHeight) continue;
    out.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  return out;
}"""

JS_TEXTS = """() => {
  const out = [];
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 12) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 20 || r.height < 10 || r.top < 0 || r.bottom > innerHeight) continue;
    out.push({t, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4.0)
    loc = page.get_by_text("分享", exact=True)
    print("页面分享按钮数:", loc.count(), flush=True)
    loc.first.click(timeout=8000)
    time.sleep(2.5)
    texts = page.evaluate(JS_TEXTS)
    print("面板:", json.dumps([t for t in texts if 200 < t["x"] < 700], ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-sheet3"), flush=True)

    names = page.evaluate(JS_POS, NAME)
    print(f"「{NAME}」:", names, flush=True)
    if names:
        n = names[0]
        btns = [q for q in page.evaluate(JS_POS, "分享")
                if q["x"] > n["x"] + 45 and abs(q["y"] - n["y"]) < 30]
        print("该行按钮:", btns, flush=True)
        if btns:
            page.mouse.click(btns[0]["x"], btns[0]["y"])
            time.sleep(2.5)
            page.kbd = None
            print("点完:", json.dumps([t for t in page.evaluate(JS_TEXTS) if 200 < t["x"] < 700],
                                     ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-after3"), flush=True)
