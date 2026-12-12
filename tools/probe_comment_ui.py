"""只读探测评论框 DOM（不发评论）：找发送按钮、@ 弹层的真实选择器。

用法：python tools/probe_comment_ui.py <视频id>
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.douyin import DouyinSession          # noqa: E402
from dafeiyu.settings import ensure_dirs, load_config  # noqa: E402

RIGHT_ZONE = """() => {
  const ed = document.querySelector('.public-DraftEditor-content');
  if (!ed) return {error: 'no editor'};
  const r = ed.getBoundingClientRect();
  const out = {editor: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}};

  out.by_class = [];
  for (const e of document.querySelectorAll('[class*="send"],[class*="Send"],[data-e2e*="send"],[data-e2e*="Send"]')) {
    const br = e.getBoundingClientRect();
    out.by_class.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,120),
      e2e: e.getAttribute('data-e2e')||'', box:{x:Math.round(br.x),y:Math.round(br.y),w:Math.round(br.width),h:Math.round(br.height)},
      disabled: e.getAttribute('aria-disabled') || e.disabled || '', html: e.outerHTML.slice(0,220)});
  }

  // 编辑器同一行、右侧 200px 内的所有小元素（发送按钮一定在这里）
  out.right_row = [];
  for (const e of document.querySelectorAll('div,span,button,svg')) {
    const br = e.getBoundingClientRect();
    if (br.width === 0 || br.width > 60 || br.height > 60) continue;
    if (br.top < r.top - 12 || br.bottom > r.top + 40) continue;
    if (br.left < r.right) continue;
    if (br.left > r.right + 120) continue;
    out.right_row.push({tag: e.tagName, cls: (e.className||'').toString().slice(0,100),
      box:{x:Math.round(br.x),y:Math.round(br.y),w:Math.round(br.width),h:Math.round(br.height)},
      html: e.outerHTML.slice(0,260)});
  }

  // 整条评论输入框容器的 html（看结构层级）
  let row = ed.parentElement ? ed.parentElement.parentElement.parentElement : null;
  out.row_html = row ? row.outerHTML.slice(0, 1500) : '';
  return out;
}"""

POPUP = """() => {
  const ed = document.querySelector('.public-DraftEditor-content');
  if (!ed) return {error: 'no editor'};
  const r = ed.getBoundingClientRect();
  const cand = [];
  for (const e of document.querySelectorAll('div')) {
    const br = e.getBoundingClientRect();
    if (br.height < 60 || br.height > 420) continue;
    if (br.width < 200 || br.width > 760) continue;
    if (br.bottom > r.top + 6) continue;          // 只在编辑器上方找
    if (br.bottom < r.top - 460) continue;
    if (e.querySelectorAll('img').length < 3) continue;
    cand.push({cls: (e.className||'').toString().slice(0,140),
               box:{x:Math.round(br.x),y:Math.round(br.y),w:Math.round(br.width),h:Math.round(br.height)},
               imgs: e.querySelectorAll('img').length,
               items: e.querySelectorAll('[class*="item"],[class*="Item"]').length,
               html: e.outerHTML.slice(0, 500)});
  }
  return {editor_top: Math.round(r.top), cand: cand.slice(0, 6)};
}"""


def main() -> int:
    vid = sys.argv[1] if len(sys.argv) > 1 else "7704278089505695333"
    ensure_dirs()
    cfg = load_config()
    with DouyinSession(cfg, headless=True) as dy:
        print("登录态:", dy.logged_in(), flush=True)
        dy.open_video(vid)
        hint = dy.page.get_by_text("留下你的精彩评论", exact=False)
        if hint.count():
            hint.first.click(timeout=8000)
            time.sleep(2.5)
        # 打一段字，看发送按钮是不是变成可点状态
        dy.page.locator(".public-DraftEditor-content").first.click()
        dy.page.keyboard.type("探测用文字不要发", delay=80)
        time.sleep(1.5)
        print("=== 有文字时的发送按钮/右侧元素 ===", flush=True)
        print(json.dumps(dy.page.evaluate(RIGHT_ZONE), ensure_ascii=False, indent=1)[:6000], flush=True)

        # 清空，再打 @ 看弹层
        dy.page.keyboard.press("Control+A")
        dy.page.keyboard.press("Delete")
        time.sleep(0.8)
        dy.page.keyboard.type("@", delay=120)
        time.sleep(random_wait := 2.5)
        print("=== @ 弹层 ===", flush=True)
        print(json.dumps(dy.page.evaluate(POPUP), ensure_ascii=False, indent=1)[:4000], flush=True)
        dy.shot("probe-comment")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
