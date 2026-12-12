import re
s=open(r"E:\AI\dsh-fish-house\lib\client.js",encoding="utf-8").read()
for kw in ["sidebarRight","function apply","const apply","inject =","registerTab","ctx.get("]:
    i=s.find(kw)
    print("###",kw,i)
    if i>=0: print(s[max(0,i-200):i+300].replace("\n"," "))
