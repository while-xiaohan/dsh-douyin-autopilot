import re,sys
PATH=r"E:\AI\DeepSeek\resources\app.asar"
data=open(PATH,"rb").read()
for k in ["右侧栏","右栏","右侧边栏","sidebar.open","openByDefault","defaultCollapsed"]:
    kb=k.encode()
    idx=0;hits=0
    while hits<4:
        i=data.find(kb,idx)
        if i==-1: break
        ctx=data[max(0,i-200):i+220]
        ctx=re.sub(rb"[^\x20-\x7e\x80-\xff]",b" ",ctx).decode("utf-8","ignore")
        ctx=re.sub(r"\s+"," ",ctx)
        print(f"--- {k} @{i}\n{ctx}\n")
        idx=i+1;hits+=1
