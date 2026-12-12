"""在 app.asar 里搜中文/英文关键词，定位「侧边栏展开/收起」相关设置与默认值。"""
from __future__ import annotations

import re
import sys

PATH = r"E:\AI\DeepSeek\resources\app.asar"
KEYS = ["侧边栏", "sideBar", "side bar", "railOpen", "sidebarCollapsed", "collapseSidebar"]


def main() -> int:
    data = open(PATH, "rb").read()
    for k in KEYS:
        kb = k.encode("utf-8")
        idx = 0
        hits = 0
        while hits < 5:
            i = data.find(kb, idx)
            if i == -1:
                break
            ctx = data[max(0, i - 180): i + 200]
            ctx = re.sub(rb"[^\x20-\x7e\x80-\xff]", b" ", ctx).decode("utf-8", "ignore")
            ctx = re.sub(r"\s+", " ", ctx)
            print(f"--- {k} @{i}\n{ctx}\n")
            idx = i + 1
            hits += 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
