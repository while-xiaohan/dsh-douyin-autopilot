import os,re
base=r"C:\Users\While-XH\AppData\Roaming\@deepseek-ai\dsh-desktop\Local Storage\leveldb"
print(os.listdir(base))
for fn in os.listdir(base):
    p=os.path.join(base,fn)
    try: s=open(p,"rb").read()
    except: continue
    for m in re.finditer(rb"dsh\.sidebar-right\.v1", s):
        print(fn, m.start(), s[max(0,m.start()-120):m.start()+260].decode("utf-8","ignore"))
