"""视频分享面板：点「捎句话」，看留言输入框长什么样（不发送）。"""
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

JS_UNIQUE = """() => {
  const seen = new Set(), out = [];
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 16) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 16 || r.height < 10) continue;
    if (r.top < 0 || r.bottom > innerHeight) continue;
    out.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
  }
  return out;
}"""

JS_EDIT = """() => {
  const out = [];
  for (const e of document.querySelectorAll('textarea,input[type=text],[contenteditable=true],.public-DraftEditor-content')) {
    const r = e.getBoundingClientRect();
    if (!r.width) continue;
    out.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,40),
              x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)});
  }
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    page.mouse.click(556, 640)
    time.sleep(2.2)
    txt = page.evaluate(JS_UNIQUE)
    row = [t for t in txt if t["t"] == NAME and t["x"] > 400][0]
    btn = [q for q in txt if q["t"] == "分享" and abs(q["y"] - row["y"]) < 26 and q["x"] > row["x"]][0]
    page.mouse.click(btn["x"], btn["y"])
    time.sleep(2.4)
    txt2 = page.evaluate(JS_UNIQUE)
    print("分享后:", json.dumps([t["t"] for t in txt2 if 400 < t["x"] < 900], ensure_ascii=False), flush=True)
    tips = [t for t in txt2 if t["t"] == "捎句话"]
    print("捎句话位置:", tips, flush=True)
    if tips:
        page.mouse.click(tips[0]["x"], tips[0]["y"])
        time.sleep(2.0)
        print("点后:", json.dumps([t["t"] for t in page.evaluate(JS_UNIQUE) if 400 < t["x"] < 900],
                                 ensure_ascii=False), flush=True)
        print("输入框:", json.dumps(page.evaluate(JS_EDIT), ensure_ascii=False), flush=True)
    print("shot:", dy.shot("vshare-note"), flush=True)
