"""摸一次评论框的真实 DOM：发送按钮、@ 弹层、编辑器的选择器都长什么样。

只读，不发评论。用法：python tools/inspect_comment_dom.py <视频id>
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.douyin import DouyinSession          # noqa: E402
from dafeiyu.settings import ensure_dirs, load_config  # noqa: E402


DUMP = """() => {
  const out = {};
  const ed = document.querySelector('.public-DraftEditor-content');
  out.editor = ed ? ed.getBoundingClientRect().toJSON() : null;
  out.editor_html = ed ? ed.outerHTML.slice(0, 800) : null;

  let row = ed;
  if (row) { for (let i = 0; i < 4 && row.parentElement; i++) row = row.parentElement; }
  out.row_html = row ? row.outerHTML.slice(0, 2000) : null;

  // 底部评论条附近所有可点的东西（编辑器没挂载时也能看到发送箭头）
  out.near_buttons = [];
  for (const b of document.querySelectorAll('button,[role="button"],div,span,svg')) {
    const br = b.getBoundingClientRect();
    if (br.width === 0 || br.height === 0 || br.width > 90 || br.height > 90) continue;
    if (br.top < innerHeight * 0.80) continue;
    if (br.left < innerWidth * 0.62) continue;
    if (b.childElementCount > 3) continue;
    out.near_buttons.push({
      tag: b.tagName, cls: (b.className || '').toString().slice(0, 100),
      aria: b.getAttribute('aria-label') || '',
      e2e: b.getAttribute('data-e2e') || '',
      txt: (b.innerText || '').slice(0, 20),
      box: {x: Math.round(br.x), y: Math.round(br.y), w: Math.round(br.width), h: Math.round(br.height)},
      html: b.outerHTML.slice(0, 200),
    });
  }
  out.near_buttons = out.near_buttons.slice(0, 25);
  return out;
}"""

POPUP = """() => {
  const ed = document.querySelector('.public-DraftEditor-content');
  if (!ed) return {found: false};
  const r = ed.getBoundingClientRect();
  const cand = [];
  for (const e of document.querySelectorAll('div,ul')) {
    const br = e.getBoundingClientRect();
    if (br.height < 80 || br.width < 200) continue;
    if (br.top > r.top || br.bottom < r.top - 500) continue;       // 弹层在编辑器上方
    const imgs = e.querySelectorAll('img').length;
    if (imgs < 3) continue;
    cand.push({cls: (e.className || '').toString().slice(0, 160),
               box: {x: Math.round(br.x), y: Math.round(br.y), w: Math.round(br.width), h: Math.round(br.height)},
               imgs, html: e.outerHTML.slice(0, 600)});
  }
  return {found: true, cand};
}"""


def main() -> int:
    vid = sys.argv[1] if len(sys.argv) > 1 else "7704278089505695333"
    ensure_dirs()
    cfg = load_config()
    with DouyinSession(cfg, headless=True) as dy:
        print("登录态:", dy.logged_in(), flush=True)
        dy.open_video(vid)
        w, h = dy._vh()
        # 先点「留下你的精彩评论吧」这个占位提示，把编辑器挂载出来
        try:
            hint = dy.page.get_by_text("留下你的精彩评论", exact=False)
            if hint.count():
                hint.first.click(timeout=8000)
                time.sleep(3)
        except Exception as e:
            print("点占位提示失败:", e)
        info = dy.page.evaluate(DUMP)
        print("EDITOR:", json.dumps(info.get("editor"), ensure_ascii=False))
        print("ROW_HTML:", info.get("row_html"))
        print("NEAR_BUTTONS:")
        for b in info.get("near_buttons") or []:
            print("  ", json.dumps(b, ensure_ascii=False))
        # 打一个 @ 看弹层结构
        try:
            dy.page.locator(".public-DraftEditor-content").first.click()
            dy.page.keyboard.type("@", delay=120)
            time.sleep(2.5)
            print("POPUP:", json.dumps(dy.page.evaluate(POPUP), ensure_ascii=False)[:3000])
        except Exception as e:
            print("弹层探测失败:", e)
        dy.shot("inspect-box")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
