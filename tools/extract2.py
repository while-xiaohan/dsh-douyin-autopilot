import json,sys,struct
from pathlib import Path
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
PREFIX="node_modules/@deepseek-ai/dsh-client-ui-sidebar-right"
OUT=Path(r"E:\AI\dafeiyu-douyin\tools\_asar_out")
raw=open(ASAR,"rb").read(12_000_000)
obj,end=json.JSONDecoder().raw_decode(raw[16:].decode("utf-8","ignore")[:8_000_000])
tree=obj["files"]
node=tree
for part in PREFIX.split("/"):
    node = node["files"][part] if "files" in node else node[part]
files=[]
def walk(n,base):
    for name,it in (n.get("files") or {}).items():
        if "files" in it: walk(it, base/name)
        else: files.append((base/name, int(it["offset"]), int(it["size"])))
walk(node, OUT/PREFIX.split("/")[-1])
data_start=16+end
rawall=open(ASAR,"rb").read()
for p,off,size in files:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(rawall[data_start+off: data_start+off+size])
print("extracted", len(files), "data_start", data_start)
for p,_o,_s in files[:12]: print(p)

