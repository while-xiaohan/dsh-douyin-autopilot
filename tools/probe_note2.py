"""分享后点捎句话，把字打进去但先不发送，看看输入框和发送按钮在哪。"""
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
    print("开面板:", dy._open_video_share_sheet(), flush=True)
    row = dy._find_friend_row(NAME)
    print("行:", row, flush=True)
    if row:
        print("点分享:", dy._click_friend_share(row), flush=True)
        time.sleep(2.0)
    tips = dy._text_points("捎句话")
    print("捎句话:", tips, flush=True)
    if tips:
        page.mouse.click(tips[0]["x"], tips[0]["y"])
        time.sleep(1.8)
    info = page.evaluate("""() => {
      const out = {ed: [], near: []};
      for (const e of document.querySelectorAll('[contenteditable=true],textarea,input[type=text],.zone-container.editor-kit-container')) {
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        out.ed.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,50),
                     x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)});
      }
      for (const e of document.querySelectorAll('div,span,button')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (!t || t.length > 10) continue;
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        if (r.left < innerWidth * 0.5) continue;
        out.near.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
      }
      return out; }""")
    print(json.dumps(info, ensure_ascii=False), flush=True)
    eds = [e for e in info["ed"] if e["x"] > 640 and e["h"] >= 20]
    print("可用输入框:", eds, flush=True)
    if eds:
        page.mouse.click(eds[0]["x"] + 10, eds[0]["y"] + 10)
        time.sleep(0.6)
        page.keyboard.type("测试一句话先别发", delay=90)
        time.sleep(0.8)
        print("输入后:", json.dumps(page.evaluate("""() => {
          const out=[];
          for (const e of document.querySelectorAll('[contenteditable=true],textarea,.zone-container.editor-kit-container')) {
            const r=e.getBoundingClientRect(); if(!r.width) continue;
            out.push({t:(e.innerText||e.value||'').trim().slice(0,40), x:Math.round(r.x), y:Math.round(r.y)});
          }
          return out; }"""), ensure_ascii=False), flush=True)
    print("shot:", dy.shot("note-probe"), flush=True)
