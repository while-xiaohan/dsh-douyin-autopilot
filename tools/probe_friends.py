"""把「分享给朋友」列表一直往下滚，看看里面到底有哪些好友。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7699427034216707658"

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    print("开面板:", dy._open_share_sheet(), flush=True)
    for i in range(8):
        names = page.evaluate("""() => {
          const out=[];
          for (const e of document.querySelectorAll('div,span,a')) {
            if (e.childElementCount) continue;
            const t=(e.innerText||'').trim();
            if (!t||t.length>12) continue;
            const r=e.getBoundingClientRect();
            if (r.width<20||r.height<10) continue;
            if (r.left<180||r.left>520) continue;
            if (r.top<500||r.bottom>900) continue;
            out.push({t,y:Math.round(r.y+r.height/2)});
          }
          return out;
        }""")
        print(i, json.dumps([n["t"] for n in names], ensure_ascii=False), flush=True)
        page.mouse.move(330, 700)
        page.mouse.wheel(0, 300)
        time.sleep(1.0)
