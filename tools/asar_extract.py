"""从 app.asar 里导出某个包的文件，用于看它的配置项。"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ASAR = r"E:\AI\DeepSeek\resources\app.asar"
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "node_modules/@deepseek-ai/dsh-client-ui-sidebar-right"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else r"E:\AI\DeepSeek\third_party\dafeiyu-douyin\tools\_asar_out")


def main() -> int:
    f = open(ASAR, "rb")
    f.read(4)
    hdr_size = struct.unpack("<I", f.read(4))[0]
    header = json.loads(f.read(hdr_size))
    # 实际数据区起点
    data_start = 8 + hdr_size
    node = header
    for part in PREFIX.split("/"):
        node = node["files"][part]

    def walk(n, base):
        for name, item in (n.get("files") or {}).items():
            rel = base / name
            if "files" in item:
                walk(item, rel)
            else:
                off = int(item["offset"])
                size = int(item["size"])
                f.seek(data_start + off)
                content = f.read(size)
                rel.parent.mkdir(parents=True, exist_ok=True)
                rel.write_bytes(content)
                print("x", rel)

    OUT.mkdir(parents=True, exist_ok=True)
    walk(node, OUT / PREFIX.split("/")[-1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

