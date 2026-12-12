"""视频分享面板：看完整结构，试「捎句话」的输入框（最后不点发送）。"""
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

JS_UNIQUE = """() => {
  const seen = new Set(), out = [];
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 16) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 16 || r.height < 10) continue;
    if (r.top < 0 || r.bottom > innerHeight) continue;
    if (r.left < 160) continue;
    const k = t + '|' + Math.round(r.y / 8);
    if (seen.has(k)) continue;
    seen.add(k);
    out.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
  }
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    row = page.evaluate("""() => {
      const out=[];
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        const r=e.getBoundingClientRect();
        if (r.top<580||r.top>700||r.left<150||r.left>820) continue;
        if (!/^[\\d.]+(万|亿)?$/.test(t)) continue;
        out.push({t,x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)});
      }
      return out; }""")
    print("counts:", row, flush=True)
    c = row[3]
    page.mouse.click(c["x"], c["y"] - 20)
    time.sleep(2.2)
    txt = page.evaluate(JS_UNIQUE)
    print("面板全量:", json.dumps([t for t in txt if 160 < t["x"] < 900], ensure_ascii=False), flush=True)
    print("shot:", dy.shot("vshare-sheet"), flush=True)

    names = [t for t in txt if t["t"] == NAME and t["x"] > 400]
    print(f"「{NAME}」:", names, flush=True)
    if names:
        n = names[0]
        btns = [q for q in txt if q["t"] == "分享" and q["x"] > n["x"] + 30 and abs(q["y"] - n["y"]) < 26]
        print("该行分享按钮:", btns, flush=True)
        if btns:
            page.mouse.click(btns[0]["x"], btns[0]["y"])
            time.sleep(2.2)
            print("分享后:", json.dumps([t["t"] for t in page.evaluate(JS_UNIQUE) if 160 < t["x"] < 900],
                                       ensure_ascii=False), flush=True)
            print("shot:", dy.shot("vshare-after"), flush=True)
