"""单独跑一次：打开抖音网页，等你扫码登录，登录态存进 profile 目录。"""
from __future__ import annotations

import time

from dafeiyu.douyin import DouyinSession
from dafeiyu.settings import ensure_dirs, load_config


def main() -> int:
    ensure_dirs()
    cfg = load_config()
    with DouyinSession(cfg, headless=False) as dy:
        if dy.logged_in():
            print("已经是登录状态，无需扫码。")
            return 0
        print("浏览器已打开抖音首页 —— 请用手机抖音 App 扫码登录（最多等 10 分钟）")
        ok = dy.wait_login(600)
        print("登录成功 ✔ 可以关掉这个窗口了" if ok else "没检测到登录，稍后重试")
        time.sleep(2 if ok else 0)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
