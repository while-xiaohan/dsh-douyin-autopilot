"""探抖音私信页：看会话列表、输入框在哪，先不发送。"""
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
    page.goto("https://www.douyin.com/user/self?showTab=message", wait_until="load", timeout=45000)
    time.sleep(5)
    print("url:", page.url, flush=True)
    print("title:", page.title(), flush=True)
    print("screenshot:", dy.shot("probe-im"), flush=True)
    info = page.evaluate("""() => {
      const out = {texts: [], editables: []};
      for (const e of document.querySelectorAll('div,span,li,a')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        if (!t || t.length > 16) continue;
        const r=e.getBoundingClientRect();
        if (r.width < 20 || r.height < 10) continue;
        out.texts.push({t, x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)});
      }
      out.texts = out.texts.slice(0, 80);
      for (const e of document.querySelectorAll('textarea,input[type=text],[contenteditable=true],.public-DraftEditor-content')) {
        const r=e.getBoundingClientRect();
        out.editables.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,40),
                            x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height)});
      }
      return out;
    }""")
    print(json.dumps(info, ensure_ascii=False), flush=True)
