import re
s=open(r"E:\AI\dsh-fish-house\lib\client.js",encoding="utf-8").read()
for m in re.finditer(r'ctx\.(get|sidebarRight|plugin)\(|inject:', s):
    seg=s[max(0,m.start()-120):m.start()+220].replace("\n"," ")
    print("|", seg, "\n")
