import os, re
root = os.path.expandvars(r"%APPDATA%\@deepseek-ai\dsh-desktop\Local Storage\leveldb")
p=os.path.join(root,"000021.ldb")
d=open(p,"rb").read()
print("size", len(d))
for m in re.finditer(rb'expanded', d):
    print("...", d[max(0,m.start()-300):m.start()+60])
    print()
