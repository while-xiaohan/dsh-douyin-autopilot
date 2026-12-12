"""匿名（未登录）打开抖音视频页，检查指定评论文本是否出现在公开评论区。

用法：python tools/check_comment_public.py <video_id> "<要查的评论文字>"
输出：是否找到 / 评论区抓到的前若干条文本，并截图到 logs/check-comment-<vid>.png
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "logs"


def main() -> int:
    if len(sys.argv) < 3:
        print("用法: check_comment_public.py <video_id> <评论文字>")
        return 2
    vid = sys.argv[1].strip()
    needle = sys.argv[2].strip()
    LOG_DIR.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome", args=["--no-sandbox"])
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 950},
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"),
            locale="zh-CN",
        )
        page = ctx.new_page()
        page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=60000)
        # 关掉可能出现的登录弹窗
        for _ in range(3):
            try:
                page.keyboard.press("Escape")
            except Exception:
                pass
            time.sleep(1)
        # 往下滚一点触发评论区懒加载
        for _ in range(4):
            page.mouse.wheel(0, 600)
            time.sleep(1.2)

        found = page.locator(f"text={needle}").count()
        texts = []
        try:
            items = page.locator('[data-e2e="comment-item"], .comment-item')
            n = min(items.count(), 30)
            for i in range(n):
                t = (items.nth(i).inner_text() or "").strip().replace("\n", " / ")
                if t:
                    texts.append(t[:140])
        except Exception as e:
            texts.append(f"<读取评论条失败: {e}>")

        shot = LOG_DIR / f"check-comment-{vid}.png"
        try:
            page.screenshot(path=str(shot), full_page=False)
        except Exception:
            pass

        print(f"命中次数: {found}")
        print(f"截图: {shot}")
        print(f"抓到评论条数: {len(texts)}")
        for i, t in enumerate(texts[:20], 1):
            print(f"  {i}. {t}")

        browser.close()
    return 0 if found else 1


if __name__ == "__main__":
    raise SystemExit(main())
