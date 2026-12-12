"""探一下抖音网页版的「分享」面板长什么样（只点开、不发，最后截图）。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"

JS_RAIL = """() => {
  const W = innerWidth, H = innerHeight;
  const out = [];
  for (const e of document.querySelectorAll('div,span,button,a,svg,img')) {
    const r = e.getBoundingClientRect();
    if (r.width < 12 || r.width > 120 || r.height < 12 || r.height > 120) continue;
    if (r.left < W * 0.72) continue;
    const t = (e.innerText || '').trim();
    const al = e.getAttribute('aria-label') || e.getAttribute('title') || '';
    out.push({t: t.slice(0, 12), al: al.slice(0, 20),
              x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  return out.slice(0, 200);
}"""

JS_PANEL = """() => {
  const out = {texts: [], items: []};
  for (const e of document.querySelectorAll('div,span,li,button,a')) {
    const r = e.getBoundingClientRect();
    if (r.width < 20 || r.height < 12) continue;
    if (r.top < innerHeight * 0.1 || r.bottom > innerHeight * 0.95) continue;
    if (r.width > innerWidth * 0.7) continue;
    if (e.childElementCount) continue;
    const t = (e.innerText || '').trim();
    if (!t || t.length > 14) continue;
    out.texts.push({t, x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2)});
  }
  out.texts = out.texts.slice(0, 120);
  return out;
}"""

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    print("=== 右侧栏候选 ===", flush=True)
    for it in page.evaluate(JS_RAIL):
        if it["t"] or it["al"]:
            print(it, flush=True)
    print("screenshot:", dy.shot("probe-rail"), flush=True)

    # 找「分享」
    clicked = False
    for sel in ("text=分享", "[aria-label*='分享']"):
        try:
            loc = page.locator(sel)
            if loc.count():
                loc.first.click(timeout=5000)
                clicked = True
                print(f"[click] {sel}", flush=True)
                break
        except Exception as e:
            print(f"[miss] {sel}: {type(e).__name__}", flush=True)
    time.sleep(2.5)
    print("=== 点开后的面板文字 ===", flush=True)
    print(json.dumps(page.evaluate(JS_PANEL), ensure_ascii=False, indent=1), flush=True)
    print("screenshot:", dy.shot("probe-share"), flush=True)
