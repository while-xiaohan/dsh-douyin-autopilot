import os, re
root = os.path.expandvars(r"%APPDATA%\@deepseek-ai\dsh-desktop\Local Storage\leveldb")
for name in ("000020.log","000021.ldb","000018.ldb"):
    p=os.path.join(root,name)
    if not os.path.isfile(p): continue
    d=open(p,"rb").read()
    for m in re.finditer(rb"dsh\.sidebar-right\.v1[^\x00]{0,80}", d):
        print(name, m.group()[:100])
    hits=[m.start() for m in re.finditer(rb'"expanded"\s*:\s*(true|false)', d)]
    print(name, "expanded 出现次数:", len(hits))
    for h in hits[:6]:
        print("   ", d[max(0,h-120):h+40])
