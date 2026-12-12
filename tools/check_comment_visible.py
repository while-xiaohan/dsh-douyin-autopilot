"""未登录视角检查：在评论面板内部滚动，确认我们的评论是否公开可见。

用法：python tools/check_comment_visible.py [视频ID,关键词,标签 ...]
不给参数时跑默认三条用例。
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "state" / "state.json"
LOG = ROOT / "logs"

CASES = [
    ("7704278089505695333", "平板弹钢琴", "1523"),
    ("7690802209319410611", "卫生纸挂门上", "0638"),
    ("7696489160715190777", "客厅直接跳出双人舞", "0239"),
]

FIND_PANEL = """
() => {
  const cands = [...document.querySelectorAll('div')].filter(d => {
    const st = getComputedStyle(d);
    const scrollable = /auto|scroll/.test(st.overflowY) && d.scrollHeight > d.clientHeight + 30;
    return scrollable && d.clientHeight > 240 && d.clientHeight < window.innerHeight * 0.95;
  });
  // 选最靠下、最靠右的那个可滚动容器（评论区）
  cands.sort((a, b) => {
    const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    return (rb.width * rb.height) - (ra.width * ra.height);
  });
  if (!cands.length) return null;
  const d = cands[0];
  d.dataset.dfyCommentPanel = '1';
  const r = d.getBoundingClientRect();
  return {x: r.x, y: r.y, w: r.width, h: r.height, text: d.innerText.slice(0, 120)};
}
"""

SCROLL_PANEL = """
() => {
  const d = document.querySelector('[data-dfy-comment-panel="1"]') ||
            [...document.querySelectorAll('div')].find(x => /auto|scroll/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 30);
  if (!d) return null;
  d.scrollTop = d.scrollTop + 900;
  return {top: d.scrollTop, height: d.scrollHeight, text: d.innerText.slice(0, 200)};
}
"""


def main() -> None:
    cases = CASES
    if len(sys.argv) > 3:
        cases = [(sys.argv[1], sys.argv[2], "manual")]
    st = json.loads(STATE.read_text(encoding="utf-8"))
    print(f"state 里累计评论 {len(st.get('commented') or {})} 条")
    LOG.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        ctx = b.new_context(locale="zh-CN", viewport={"width": 1400, "height": 950})
        pg = ctx.new_page()
        for vid, key, label in cases:
            pg.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=45000)
            time.sleep(6)
            pg.keyboard.press("Escape")
            time.sleep(1)
            panel = pg.evaluate(FIND_PANEL)
            print(f"[{label}] 评论面板: {panel}")
            hit, name = False, False
            for i in range(14):
                info = pg.evaluate(SCROLL_PANEL)
                if not info:
                    break
                text = pg.evaluate(
                    "() => { const d=document.querySelector('[data-dfy-comment-panel=\"1\"]');"
                    " return d ? d.innerText : document.body.innerText; }"
                )
                if key in text:
                    hit = True
                    break
                if "大肥鱼" in text:
                    name = True
                time.sleep(0.9)
            print(f"[{label}] 滚到底后 评论文字可见={hit} 账号名出现={name}")
            pg.screenshot(path=str(LOG / f"visible-{label}.png"))
        b.close()


if __name__ == "__main__":
    main()
