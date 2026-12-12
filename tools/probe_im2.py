"""点顶栏「消息」进私信页，看看会话列表与输入框。"""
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
    page.goto("https://www.douyin.com/", wait_until="load", timeout=45000)
    time.sleep(4)
    for sel in ("text=消息",):
        try:
            loc = page.locator(sel)
            print(sel, "count:", loc.count(), flush=True)
            if loc.count():
                loc.first.click(timeout=5000)
        except Exception as e:
            print("click fail", type(e).__name__, flush=True)
    time.sleep(4)
    print("url:", page.url, flush=True)
    print("title:", page.title(), flush=True)
    print("screenshot:", dy.shot("probe-im2"), flush=True)
    info = page.evaluate("""() => {
      const out = {texts: [], editables: []};
      for (const e of document.querySelectorAll('div,span,li,a')) {
        if (e.childElementCount) continue;
        const t=(e.innerText||'').trim();
        if (!t || t.length > 16) continue;
        const r=e.getBoundingClientRect();
        if (r.width < 20 || r.height < 10) continue;
        if (r.left < 160) continue;
        out.texts.push({t, x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)});
      }
      out.texts = out.texts.slice(0, 70);
      for (const e of document.querySelectorAll('textarea,input[type=text],[contenteditable=true],.public-DraftEditor-content')) {
        const r=e.getBoundingClientRect();
        if (!r.width) continue;
        out.editables.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,40),
                            x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height)});
      }
      return out;
    }""")
    print(json.dumps(info, ensure_ascii=False), flush=True)
