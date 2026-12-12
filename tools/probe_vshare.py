"""试试点动作栏「分享」那个数字，看弹出的是不是视频的分享面板（而不是某条评论的）。"""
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

JS_ROW = """() => {
  const out = [];
  for (const e of document.querySelectorAll('div,span')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    const r = e.getBoundingClientRect();
    if (r.top < 580 || r.top > 720) continue;
    if (r.left < 150 || r.left > 820) continue;
    if (r.width < 8 || r.height < 6) continue;
    out.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2),
              p: e.parentElement ? e.parentElement.tagName : ''});
  }
  return out;
}"""

JS_TEXTS = """() => {
  const out = [];
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    const t = (e.innerText || '').trim();
    if (!t || t.length > 14) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 16 || r.height < 10) continue;
    if (r.top < 0 || r.bottom > innerHeight) continue;
    out.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
  }
  return out.slice(0, 120);
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    row = page.evaluate(JS_ROW)
    print("动作栏元素:", json.dumps(row, ensure_ascii=False), flush=True)
    counts = [r for r in row if re.search(r"万|亿|^\d+$", r["t"])]
    print("counts:", counts, flush=True)
    if len(counts) >= 4:
        c = counts[3]
        page.mouse.click(c["x"], c["y"])
        time.sleep(2.4)
        print("点数字后的文字:", json.dumps([t["t"] for t in page.evaluate(JS_TEXTS)],
                                          ensure_ascii=False), flush=True)
        print("shot:", dy.shot("probe-vshare"), flush=True)
