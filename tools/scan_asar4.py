"""看宿主在启动时怎么决定激活哪个 panel / 是否展开右栏。"""
from __future__ import annotations

import re
import sys

PATH = r"E:\AI\DeepSeek\resources\app.asar"


def show(data: bytes, key: bytes, before=260, after=260, limit=8):
    idx = 0
    hits = 0
    while hits < limit:
        i = data.find(key, idx)
        if i == -1:
            break
        ctx = data[max(0, i - before): i + after]
        ctx = re.sub(rb"[^\x20-\x7e\x80-\xff]", b" ", ctx).decode("utf-8", "ignore")
        ctx = re.sub(r"\s+", " ", ctx)
        print(f"--- {key.decode()} @{i}\n{ctx}\n")
        idx = i + 1
        hits += 1


def main() -> int:
    data = open(PATH, "rb").read()
    show(data, b"activePanelId", limit=6)
    show(data, b"openRightbar(", limit=6)
    return 0


if __name__ == "__main__":
    sys.exit(main())
