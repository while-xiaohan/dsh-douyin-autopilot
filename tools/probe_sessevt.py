import re
ASAR=r"E:\AI\DeepSeek\resources\app.asar"
raw=open(ASAR,"rb").read()
hits=[m.start() for m in re.finditer(rb"session/event", raw)]
print("hits", len(hits))
for off in hits[:6]:
    seg=raw[max(0,off-260):off+260].decode("utf-8","ignore").replace("\n"," ")
    print("----", off)
    print(seg)
