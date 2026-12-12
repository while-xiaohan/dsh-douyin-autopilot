"""捎句话输入框打完字后，找发送按钮（不点发送）。"""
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

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    dy._open_video_share_sheet()
    row = dy._find_friend_row(NAME)
    dy._click_friend_share(row)
    time.sleep(2.0)
    tips = dy._text_points("捎句话")
    page.mouse.click(tips[0]["x"], tips[0]["y"])
    time.sleep(1.8)
    ed = page.evaluate("""() => {
      for (const e of document.querySelectorAll('.zone-container.editor-kit-container')) {
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
      }
      return null; }""")
    page.mouse.click(ed["x"] + 20, ed["y"] + 10)
    page.keyboard.type("测试一句话先别发", delay=80)
    time.sleep(0.9)
    near = page.evaluate("""() => {
      const out = [];
      for (const e of document.querySelectorAll('div,span,button,svg,img')) {
        const r = e.getBoundingClientRect();
        if (!r.width || r.width > 120 || r.height > 120) continue;
        if (r.left < 880) continue;
        if (r.top < 760) continue;
        out.push({tag: e.tagName, t: (e.innerText||'').trim().slice(0,10),
                  al: e.getAttribute('aria-label')||'', cls:(e.className||'').toString().slice(0,30),
                  x: Math.round(r.x+r.width/2), y: Math.round(r.y+r.height/2)});
      }
      return out; }""")
    print("输入框:", ed, flush=True)
    print("附近元素:", json.dumps(near, ensure_ascii=False), flush=True)
    print("shot:", dy.shot("note-send-probe"), flush=True)
