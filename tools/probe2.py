import json,sys
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
raw=open(ASAR,"rb").read(12_000_000)
obj,end=json.JSONDecoder().raw_decode(raw[16:].decode("utf-8","ignore")[:8_000_000])
print("top keys:", list(obj.keys())[:20])
top=obj["files"] if "files" in obj else obj
print("levels:", list(top.keys())[:20])
for k,v in list(top.items())[:5]:
    print(k, "has files:", "files" in v, "children:", list((v.get("files") or {}).keys())[:8])
