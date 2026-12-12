import json
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
raw=open(ASAR,"rb").read(12_000_000)
obj,end=json.JSONDecoder().raw_decode(raw[16:].decode("utf-8","ignore")[:8_000_000])
tree=obj["files"]
print(list(tree["dsh"]["files"].keys()))
print(list(tree["dsh"]["files"]["node_modules"]["files"].keys())[:5])
