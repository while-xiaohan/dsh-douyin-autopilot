import re
p=r"C:\Users\While-XH\.dsh\profiles\desktop\node_modules\dsh-better-sidebar\lib\client.js"
s=open(p,encoding="utf-8",errors="ignore").read()
for m in re.finditer(r"sidebarRight|toggleExpanded|openRightbar|setExpanded", s):
    print("----", m.start())
    print(s[max(0,m.start()-250):m.start()+350].replace("\n"," "))
