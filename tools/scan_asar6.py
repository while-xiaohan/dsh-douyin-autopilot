import re
PATH=r"E:\AI\DeepSeek\resources\app.asar"
data=open(PATH,"rb").read()
for k in ["settings.sidebar","sidebar.defaultOpen","startCollapsed","initiallyOpen","sidebarInitiallyOpen","openSidebarOnStart"]:
    kb=k.encode(); idx=0; hits=0
    while hits<4:
        i=data.find(kb,idx)
        if i==-1: break
        ctx=re.sub(rb"[^\x20-\x7e\x80-\xff]",b" ",data[max(0,i-240):i+280]).decode("utf-8","ignore")
        ctx=re.sub(r"\s+"," ",ctx)
        print(f"--- {k} @{i}\n{ctx}\n")
        idx=i+1;hits+=1
