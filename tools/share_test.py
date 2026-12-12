"""实测：视频页点「分享」→ 面板里给好友点「分享」，看会不会真发出去。"""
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
    if (r.width < 20 || r.height < 10) continue;
    out.push({t, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4.0)
    shares = page.evaluate(JS_POS, "分享")
    print("页面上「分享」的位置:", shares, flush=True)
    if not shares:
        print("没有分享按钮", flush=True)
        raise SystemExit(1)
    # 取最靠上那个（视频信息区的分享），避免点进评论区深处
    s = min(shares, key=lambda p: p["y"])
    page.mouse.click(s["x"], s["y"])
    time.sleep(2.5)
    visible = [t for t in page.evaluate(JS_TEXTS) if 4 < t["y"] < 900]
    print("面板:", json.dumps(visible, ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-sheet"), flush=True)

    names = page.evaluate(JS_POS, NAME)
    print(f"「{NAME}」位置:", names, flush=True)
    rows = [p for p in names if p["y"] > 0]
    if rows:
        row = rows[-1]
        btns = [q for q in page.evaluate(JS_POS, "分享")
                if q["x"] > row["x"] + 50 and abs(q["y"] - row["y"]) < 30]
        print("该行分享按钮:", btns, flush=True)
        if btns:
            page.mouse.click(btns[0]["x"], btns[0]["y"])
            time.sleep(2.2)
            print("点完面板:", json.dumps([t for t in page.evaluate(JS_TEXTS) if 4 < t["y"] < 900],
                                         ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-after"), flush=True)
