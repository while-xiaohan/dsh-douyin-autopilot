import re
PATH=r"E:\AI\DeepSeek\resources\app.asar"
data=open(PATH,"rb").read()
seg=data[58150000:58172000]
seg=re.sub(rb"[^\x20-\x7e\x80-\xff]",b" ",seg).decode("utf-8","ignore")
seg=re.sub(r"\s+"," ",seg)
for m in re.finditer(r"(dsh-[a-z0-9-]+)", seg):
    pass
print(seg[:1200])
print("...")
for kw in ["@deepseek-ai/dsh-", "package", "sidebar"]:
    for m in re.finditer(re.escape(kw), seg):
        s=seg[max(0,m.start()-60):m.start()+80]
        print("HIT:", s.replace("\n"," "))
    break
