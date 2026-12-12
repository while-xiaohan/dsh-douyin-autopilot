"""点私信输入框右边那颗图标发送留言，验证输入框被清空。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dafeiyu.settings import load_config
from dafeiyu.douyin import DouyinSession

VID = sys.argv[1] if len(sys.argv) > 1 else "7694768667078167817"
NAME = sys.argv[2] if len(sys.argv) > 2 else "不乐乐"
TEXT = sys.argv[3] if len(sys.argv) > 3 else "这条钢琴即兴是真顶，最后十秒直接绷不住了"

with DouyinSession(load_config()) as dy:
    page = dy.page
    dy.open_video(VID)
    time.sleep(4)
    dy._open_video_share_sheet()
    row = dy._find_friend_row(NAME)
    dy._click_friend_share(row)
    time.sleep(2.0)
    tips = dy._text_points("捎句话")
    page.mouse.click(tips[0]["x"], tips[0]["y"])
    time.sleep(1.8)
    ed = page.evaluate("""() => {
      for (const e of document.querySelectorAll('.zone-container.editor-kit-container')) {
        const r = e.getBoundingClientRect();
        if (!r.width) continue;
        return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)};
      }
      return null; }""")
    page.mouse.click(ed["x"] + 30, ed["y"] + 10)
    page.keyboard.type(TEXT, delay=90)
    time.sleep(0.8)

    btn = page.evaluate("""() => {
      const act = document.querySelector('.messageMsgInputinputAction') || document.querySelector('[class*="inputAction"]');
      if (!act) return null;
      const r = act.getBoundingClientRect();
      return {x: Math.round(r.right - 12), y: Math.round(r.y + r.height / 2), w: Math.round(r.width)};
    }""")
    print("发送按钮:", btn, flush=True)
    if btn:
        page.mouse.click(btn["x"], btn["y"])
    else:
        page.keyboard.press("Enter")
    time.sleep(2.2)
    left = page.evaluate("""() => { let t=''; for (const e of document.querySelectorAll('.zone-container.editor-kit-container')) t += (e.innerText||''); return t.trim().slice(0,30); }""")
    print("输入框残留:", repr(left), flush=True)
    shown = page.evaluate("""(need) => {
      for (const e of document.querySelectorAll('div,span')) {
        if (e.childElementCount) continue;
        const t = (e.innerText || '').trim();
        if (t.indexOf(need) >= 0) return true;
      }
      return false; }""", TEXT[:8])
    print("聊天里出现这句话:", shown, flush=True)
    print("shot:", dy.shot("note-sent"), flush=True)
