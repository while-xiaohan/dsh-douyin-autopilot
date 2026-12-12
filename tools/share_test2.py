"""点动作栏第 4 个（分享）→ 看面板 → 给好友点分享。"""
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"
NAME = sys.argv[2] if len(sys.argv) > 2 else "不乐乐"

JS_ROW = """() => {
  const out = [];
  for (const e of document.querySelectorAll('div,span')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    const r = e.getBoundingClientRect();
    if (r.top < 600 || r.top > 700) continue;
    if (r.left < 180 || r.left > 800) continue;
    if (r.width < 10 || r.height < 8) continue;
    out.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
  }
  return out;
}"""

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
    row = [r for r in page.evaluate(JS_ROW) if re.search(r"万|亿|^\d+$", r["t"])]
    print("动作栏:", row, flush=True)
    if len(row) < 4:
        raise SystemExit("动作栏项目不够")
    share_btn = row[3]
    page.mouse.click(share_btn["x"], share_btn["y"] - 24)
    time.sleep(2.5)
    texts = [t for t in page.evaluate(JS_TEXTS) if 0 < t["y"] < 900]
    print("面板文字:", json.dumps(texts, ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-sheet2"), flush=True)

    names = page.evaluate(JS_POS, NAME)
    print(f"「{NAME}」:", names, flush=True)
    if names:
        rows = [p for p in names if 0 < p["y"] < 900]
        if rows:
            n = rows[-1]
            btns = [q for q in page.evaluate(JS_POS, "分享")
                    if q["x"] > n["x"] + 45 and abs(q["y"] - n["y"]) < 28]
            print("按钮:", btns, flush=True)
            if btns:
                page.mouse.click(btns[0]["x"], btns[0]["y"])
                time.sleep(2.5)
                print("点完:", json.dumps([t for t in page.evaluate(JS_TEXTS) if 0 < t["y"] < 900],
                                         ensure_ascii=False), flush=True)
    print("shot:", dy.shot("share-after2"), flush=True)
