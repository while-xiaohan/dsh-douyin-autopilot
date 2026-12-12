"""点视频动作栏的分享图标，去重后看看弹出了什么。"""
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

JS_UNIQUE = """() => {
  const seen = new Set(), out = [];
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 14) continue;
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
    for pt in [(556, 634), (556, 640), (556, 650)]:
        page.mouse.click(pt[0], pt[1])
        time.sleep(1.8)
        txt = page.evaluate(JS_UNIQUE)
        sheet = [t for t in txt if "分享给朋友" in t["t"] or "复制链接" in t["t"] or "捎句话" in t["t"]]
        print(pt, "->", json.dumps([t["t"] for t in txt if 160 < t["x"] < 800], ensure_ascii=False)[:900], flush=True)
        if sheet:
            print("命中面板:", json.dumps(sheet, ensure_ascii=False), flush=True)
            break
    print("shot:", dy.shot("probe-vshare2"), flush=True)
