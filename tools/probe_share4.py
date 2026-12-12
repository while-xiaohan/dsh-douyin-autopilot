"""悬浮右侧小图标，看它弹出的提示词，找出「分享」那颗（不点击，只 hover）。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"

JS_ICONS = """() => {
  const W = innerWidth, H = innerHeight;
  const out = [];
  for (const e of document.querySelectorAll('div,button')) {
    const r = e.getBoundingClientRect();
    if (r.width < 22 || r.width > 64 || r.height < 22 || r.height > 64) continue;
    if (r.left < W * 0.66) continue;
    if (r.top < 80 || r.bottom > H - 20) continue;
    if (e.innerText && e.innerText.trim().length > 2) continue;   // 有字的（关注/下载）跳过
    out.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
              w: Math.round(r.width), h: Math.round(r.height)});
  }
  return out;
}"""

JS_TIP = """(pt) => {
  const out = [];
  for (const e of document.querySelectorAll('div,span')) {
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 8) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    if (Math.abs((r.y + r.height / 2) - pt.y) > 70) continue;
    if (Math.abs((r.x + r.width / 2) - pt.x) > 120) continue;
    out.push(t);
  }
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4.5)
    icons = page.evaluate(JS_ICONS)
    print("候选图标:", len(icons), flush=True)
    for it in icons:
        page.mouse.move(it["x"], it["y"])
        time.sleep(0.9)
        print(json.dumps({**it, "tip": page.evaluate(JS_TIP, it)}, ensure_ascii=False), flush=True)
    print("screenshot:", dy.shot("probe-share4"), flush=True)
