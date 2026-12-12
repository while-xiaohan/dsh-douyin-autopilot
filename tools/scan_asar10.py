import re
PATH=r"E:\AI\DeepSeek\resources\app.asar"
data=open(PATH,"rb").read()
seg=data[58165000:58190000]
txt=re.sub(rb"[^\x20-\x7e\x80-\xff]",b" ",seg).decode("utf-8","ignore")
for m in re.finditer(r"src/[a-zA-Z0-9_/\.\-]+\.ts", txt):
    print("SRC:", m.group(0))
for kw in ["@deepseek-ai/"]:
    for m in re.finditer(re.escape(kw), txt):
        print("PKG:", txt[m.start():m.start()+60].replace("\n"," "))
