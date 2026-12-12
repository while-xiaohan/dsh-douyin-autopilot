"""点顶栏「消息」坐标，确认私信页长什么样。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

with DouyinSession(load_config()) as dy:
    page = dy.page
    page.goto("https://www.douyin.com/jingxuan", wait_until="load", timeout=45000)
    time.sleep(3.5)
    # 顶栏「消息」：在 y≈28 那一行找文字完全等于“消息”的，取最右一个
    pts = page.evaluate("""() => {
      const out=[];
      for (const e of document.querySelectorAll('div,span,a')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        if (t !== '消息') continue;
        const r=e.getBoundingClientRect();
        if (r.width<10) continue;
        out.push({x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)});
      }
      return out;
    }""")
    print("消息候选:", pts, flush=True)
    top = [p for p in pts if p["y"] < 60]
    if top:
        page.mouse.click(top[0]["x"], top[0]["y"])
        time.sleep(3.5)
    print("url:", page.url, flush=True)
    print("title:", page.title(), flush=True)
    print("screenshot:", dy.shot("probe-im3"), flush=True)
    info = page.evaluate("""() => {
      const out={texts:[], editables:[]};
      for (const e of document.querySelectorAll('div,span,li,a')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        if (!t || t.length>16) continue;
        const r=e.getBoundingClientRect();
        if (r.width<20 || r.height<10) continue;
        out.texts.push({t, x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)});
      }
      out.texts=out.texts.slice(0,60);
      for (const e of document.querySelectorAll('textarea,input[type=text],[contenteditable=true],.public-DraftEditor-content')) {
        const r=e.getBoundingClientRect(); if (!r.width) continue;
        out.editables.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,36),
                            x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height)});
      }
      return out;
    }""")
    print(json.dumps(info, ensure_ascii=False), flush=True)
