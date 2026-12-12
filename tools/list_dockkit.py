import json
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
raw=open(ASAR,"rb").read(20_000_000)
obj,end=json.JSONDecoder().raw_decode(raw[16:].decode("utf-8","ignore")[:12000000])
hits=[]
def walk(n,base):
    for name,it in (n.get("files") or {}).items():
        p=base+"/"+name
        if "files" in it: walk(it,p)
        elif "dockkit" in p:
            hits.append((p,int(it["offset"]),int(it["size"])))
walk(obj,"")
print("header end",end)
for h in hits[:40]: print(h)
print("total hits",len(hits))
