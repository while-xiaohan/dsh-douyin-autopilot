"""把视频右侧竖排按钮全部列出来（标签、位置、子节点），找到「分享」。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"

JS = """() => {
  const W = innerWidth, H = innerHeight;
  const res = {W, H, items: []};
  for (const e of document.querySelectorAll('div,button,span,a')) {
    const r = e.getBoundingClientRect();
    if (r.width < 24 || r.width > 90 || r.height < 24 || r.height > 90) continue;
    if (r.left < W * 0.78) continue;
    if (r.top < 30 || r.bottom > H - 10) continue;
    const t = (e.innerText || '').trim().slice(0, 8);
    const al = e.getAttribute('aria-label') || '';
    const cls = (e.className || '').toString().slice(0, 46);
    res.items.push({x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2),
                    w: Math.round(r.width), t, al, cls,
                    svg: e.querySelectorAll('svg,img').length});
  }
  return res;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4.5)
    data = page.evaluate(JS)
    print("viewport", data["W"], data["H"], flush=True)
    for it in data["items"]:
        print(json.dumps(it, ensure_ascii=False), flush=True)
    print("screenshot:", dy.shot("probe-share3"), flush=True)
