import re
PATH=r"E:\AI\DeepSeek\resources\app.asar"
data=open(PATH,"rb").read()
kb=b"openRightbar("
idx=0; n=0
while True:
    i=data.find(kb,idx)
    if i==-1: break
    ctx=re.sub(rb"[^\x20-\x7e\x80-\xff]",b" ",data[max(0,i-120):i+160]).decode("utf-8","ignore")
    ctx=re.sub(r"\s+"," ",ctx)
    print(f"@{i}: {ctx}")
    idx=i+1; n+=1
print("total", n)
