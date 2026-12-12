import json, sys, time
from pathlib import Path
ROOT = Path(r"E:\AI\dafeiyu-douyin"); sys.path.insert(0, str(ROOT))
from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession
with DouyinSession(load_config()) as dy:
    page = dy.page
    page.goto("https://www.douyin.com/jingxuan", wait_until="load", timeout=45000)
    time.sleep(3.5)
    print("before:", page.url)
    page.mouse.click(1158, 28); time.sleep(4)
    print("after:", page.url, page.title())
    print("shot:", dy.shot("probe-im4"))
    info = page.evaluate("""() => {
      const out={texts:[],editables:[]};
      for (const e of document.querySelectorAll('div,span,li,a')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim(); if(!t||t.length>16) continue;
        const r=e.getBoundingClientRect(); if(r.width<20||r.height<10) continue;
        if (r.left<160) continue;
        out.texts.push({t,x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)});
      }
      out.texts=out.texts.slice(0,50);
      for (const e of document.querySelectorAll('textarea,input[type=text],[contenteditable=true]')) {
        const r=e.getBoundingClientRect(); if(!r.width) continue;
        out.editables.push({tag:e.tagName,cls:(e.className||'').toString().slice(0,36),x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)});
      }
      return out; }""")
    print(json.dumps(info, ensure_ascii=False))
