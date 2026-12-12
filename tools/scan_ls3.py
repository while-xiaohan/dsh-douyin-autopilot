import os, re
root = os.path.expandvars(r"%APPDATA%\@deepseek-ai\dsh-desktop\Local Storage\leveldb")
for name in ("000020.log","000021.ldb"):
    p=os.path.join(root,name)
    d=open(p,"rb").read()
    for pat in (b'"expanded"', b"expanded", b"expanded".decode().encode("utf-16-le")):
        hits=[m.start() for m in re.finditer(re.escape(pat), d)]
        print(name, repr(pat[:12]), len(hits))
    # 展示最近的 expanded 上下文
    u16 = "expanded".encode("utf-16-le")
    for h in [m.start() for m in re.finditer(re.escape(u16), d)][:4]:
        seg=d[max(0,h-40):h+120]
        print("   ", seg)
