"""校准 asar 数据区起点并列出包内文件（先看结构，再导出）。"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ASAR = r"E:\AI\DeepSeek\resources\app.asar"
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "node_modules/@deepseek-ai/dsh-client-ui-sidebar-right"


def main() -> int:
    raw = open(ASAR, "rb").read(12_000_000)
    dec = json.JSONDecoder()
    # JSON 从第 16 字节开始
    obj, end = dec.raw_decode(raw[16:].decode("utf-8", "ignore")[:8_000_000])
    print("json end abs:", 16 + end)
    node = obj
    for part in PREFIX.split("/"):
        node = node["files"][part]
    entries = []

    def walk(n, base):
        for name, item in (n.get("files") or {}).items():
            if "files" in item:
                walk(item, Path(base) / name)
            else:
                entries.append((str(Path(base) / name), int(item["offset"]), int(item["size"])))

    walk(node, Path(PREFIX.split("/")[-1]))
    print("files:", len(entries))
    for e in entries[:15]:
        print(e)
    # 用第一个文件校准
    name, off, size = entries[0]
    for guess in (16 + end, 8 + struct.unpack("<I", raw[4:8])[0]):
        with open(ASAR, "rb") as f:
            f.seek(guess + off)
            head = f.read(min(size, 80))
        print(f"guess data_start={guess}: {head[:60]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
