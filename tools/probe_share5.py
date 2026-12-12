"""找 class/属性里带 share 的元素，以及视频动作栏那一排按钮的位置。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4.0)
    data = page.evaluate("""() => {
      const out = {share: [], row: []};
      for (const e of document.querySelectorAll('*')) {
        const c = (e.className || '').toString();
        if (!c) continue;
        if (!/share|Share|shareIcon|share-icon/i.test(c)) continue;
        const r = e.getBoundingClientRect();
        out.share.push({tag: e.tagName, cls: c.slice(0, 60),
                        x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2),
                        w: Math.round(r.width), h: Math.round(r.height)});
      }
      out.share = out.share.slice(0, 40);
      // 动作栏（点赞/评论/收藏/分享/举报）那一排
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        const r = e.getBoundingClientRect();
        if (r.top < 600 || r.top > 700) continue;
        if (r.left < 180 || r.left > 800) continue;
        if (r.width < 10 || r.height < 8) continue;
        out.row.push({t, x: Math.round(r.x + r.width/2), y: Math.round(r.y + r.height/2)});
      }
      out.row = out.row.slice(0, 40);
      return out;
    }""")
    print(json.dumps(data, ensure_ascii=False, indent=1), flush=True)
    print("shot:", dy.shot("probe-share5"), flush=True)
