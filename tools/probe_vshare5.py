"""实测「分享视频 + 捎句话」：分享后点捎句话，打字发送（会真的发一条私信）。"""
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
NOTE = sys.argv[3] if len(sys.argv) > 3 else "这条钢琴即兴是真顶，最后十秒直接绷不住了"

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

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    page.mouse.click(556, 640)
    time.sleep(2.2)
    txt = page.evaluate(JS_UNIQUE)
    print("sheet:", dy._share_sheet_open(), flush=True)
    row = [t for t in txt if t["t"] == NAME and t["x"] > 400][0]
    btn = [q for q in txt if q["t"] == "分享" and abs(q["y"] - row["y"]) < 26 and q["x"] > row["x"]][0]
    page.mouse.click(btn["x"], btn["y"])
    time.sleep(2.2)
    note_btn = [t for t in page.evaluate(JS_UNIQUE) if t["t"] == "捎句话"]
    print("捎句话:", note_btn, flush=True)
    if note_btn:
        page.mouse.click(note_btn[0]["x"], note_btn[0]["y"])
        time.sleep(1.8)
        # 点那个留言输入框
        ed = page.evaluate("""() => {
          const out=[];
          for (const e of document.querySelectorAll('.zone-container.editor-kit-container,[contenteditable=true]')) {
            const r=e.getBoundingClientRect();
            if (!r.width) continue;
            out.push({x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2), w:Math.round(r.width)});
          }
          return out; }""")
        print("输入框:", ed, flush=True)
        if ed:
            page.mouse.click(ed[0]["x"], ed[0]["y"])
            time.sleep(0.8)
            page.keyboard.type(NOTE, delay=90)
            time.sleep(0.6)
            page.keyboard.press("Enter")
            time.sleep(2.2)
            after = page.evaluate(JS_UNIQUE)
            print("输入框内容还在吗:", [e for e in page.evaluate("""() => {
              const out=[];
              for (const e of document.querySelectorAll('.zone-container.editor-kit-container')) out.push((e.innerText||'').trim().slice(0,30));
              return out; }""")], flush=True)
            print("页面里有这句话:", any(NOTE[:8] in t["t"] for t in after), flush=True)
    print("shot:", dy.shot("vshare-note2"), flush=True)
