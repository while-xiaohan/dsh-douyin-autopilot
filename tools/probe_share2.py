"""点开分享面板 → 给「不乐乐」点一次分享，观察面板反馈（会真的发一条私信，用于验证流程）。"""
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

JS_TEXT_POS = """(need) => {
  const out = [];
  for (const e of document.querySelectorAll('div,span,a,button')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (t !== need) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 10 || r.height < 8) continue;
    out.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
              l: Math.round(r.left), w: Math.round(r.width)});
  }
  return out;
}"""

JS_PANEL_TEXT = """() => {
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
    time.sleep(4.5)

    # 右侧竖排的「分享」图标（评论里也有分享按钮，只认最右边那一列）
    pts = page.evaluate(JS_TEXT_POS, "分享")
    rail = [p for p in pts if p["l"] > page.evaluate("() => innerWidth * 0.7")]
    print("分享候选:", pts, flush=True)
    if not rail:
        print("找不到右侧分享按钮", flush=True)
        raise SystemExit(1)
    p = max(rail, key=lambda x: x["x"])
    page.mouse.click(p["x"], p["y"])
    time.sleep(2.2)
    print("面板:", json.dumps([t for t in page.evaluate(JS_PANEL_TEXT) if 200 < t["y"] < 900],
                              ensure_ascii=False), flush=True)

    # 找到好友名那一行，点它右边那颗「分享」
    names = page.evaluate(JS_TEXT_POS, NAME)
    print(f"「{NAME}」候选:", names, flush=True)
    if not names:
        print("面板里没这个人", flush=True)
        print("screenshot:", dy.shot("probe-share2"), flush=True)
        raise SystemExit(0)
    row = names[len(names) // 2]
    btns = [q for q in page.evaluate(JS_TEXT_POS, "分享")
            if q["x"] > row["x"] + 60 and abs(q["y"] - row["y"]) < 40]
    print("这一行的分享按钮:", btns, flush=True)
    if not btns:
        print("screenshot:", dy.shot("probe-share2"), flush=True)
        raise SystemExit(0)
    page.mouse.click(btns[0]["x"], btns[0]["y"])
    time.sleep(2.0)
    print("点完面板:", json.dumps([t for t in page.evaluate(JS_PANEL_TEXT) if 200 < t["y"] < 900],
                                 ensure_ascii=False), flush=True)
    print("screenshot:", dy.shot("probe-share2"), flush=True)
