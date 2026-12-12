import json
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
raw=open(ASAR,"rb").read(12_000_000)
obj,end=json.JSONDecoder().raw_decode(raw[16:].decode("utf-8","ignore")[:8_000_000])
nm=obj["files"]["dsh"]["files"]["node_modules"]["files"]["@deepseek-ai"]["files"]
print([k for k in nm if "sidebar" in k])
print(len(nm))
