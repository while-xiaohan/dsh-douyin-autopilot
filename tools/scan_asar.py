"""在 app.asar 里搜字符串，看看宿主有没有「侧边栏默认展开」这类配置项。"""
from __future__ import annotations

import re
import sys

PATH = r"E:\AI\DeepSeek\resources\app.asar"
KEYS = [b"defaultOpen", b"openOnStart", b"sidebarOpen", b"sidePanelOpen", b"rightPanel", b"rightSidebar"]


def main() -> int:
    data = open(PATH, "rb").read()
    print("size", len(data))
    for k in KEYS:
        idx = 0
        hits = 0
        while hits < 6:
            i = data.find(k, idx)
            if i < -1 or i == -1:
                break
            ctx = data[max(0, i - 120): i + 160]
            ctx = re.sub(rb"[^\x20-\x7e]", b" ", ctx).decode("ascii", "ignore")
            print(f"--- {k.decode()} @{i}\n{ctx}\n")
            idx = i + 1
            hits += 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
