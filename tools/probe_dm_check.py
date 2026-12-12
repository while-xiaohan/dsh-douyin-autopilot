"""看私信会话里最近几条消息的文本，确认这次转的是「视频」还是「某条评论」。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

NAME = sys.argv[1] if len(sys.argv) > 1 else "不乐乐"

with DouyinSession(load_config()) as dy:
    page = dy.page
    page.goto("https://www.douyin.com/jingxuan", wait_until="load", timeout=45000)
    time.sleep(4)
    # 顶栏「消息」：坐标法点开
    for pt in [(1158, 28), (1150, 28), (1160, 30)]:
        page.mouse.click(pt[0], pt[1])
        time.sleep(3)
        if page.evaluate("() => !!document.querySelector('.zone-container.editor-kit-container')"):
            break
    print("url:", page.url, flush=True)
    conv = page.evaluate("""(name) => {
      const out = [];
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (t !== name) continue;
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        out.push({x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
      }
      return out; }""", NAME)
    print("会话里的名字:", conv, flush=True)
    if conv:
        page.mouse.click(conv[0]["x"], conv[0]["y"])
        time.sleep(2.5)
    msgs = page.evaluate("""() => {
      const out = [];
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (!t || t.length > 40) continue;
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        if (r.left < innerWidth * 0.5) continue;
        out.push({t, y: Math.round(r.y + r.height/2)});
      }
      return out.slice(0, 60); }""")
    print(json.dumps(msgs, ensure_ascii=False), flush=True)
    print("shot:", dy.shot("dm-check"), flush=True)
