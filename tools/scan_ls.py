import glob, os, json, re
root = os.path.expandvars(r"%APPDATA%\@deepseek-ai\dsh-desktop\Local Storage\leveldb")
files = sorted(glob.glob(root + r"\*"), key=os.path.getmtime)[-6:]
print("scan:", [os.path.basename(f) for f in files])
for f in files:
    if not os.path.isfile(f): continue
    data = open(f, "rb").read()
    idx = 0
    while True:
        i = data.find(b"dsh.sidebar-right.v1", idx)
        if i < -1 or i == -1: break
        seg = data[i:i+2400]
        # 取出其中的 expanded 字段
        m = re.findall(rb'"expanded":(true|false)', seg)
        print(os.path.basename(f), "->", m[:4])
        idx = i + 1
