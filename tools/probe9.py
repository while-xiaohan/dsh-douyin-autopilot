import os,re
base=r"C:\Users\While-XH\.dsh\profiles\desktop\node_modules"
plugins=["dsh-pet","dsh-whale-widget","dsh-breeze-voice","dsh-qqmusic-plugin","dsh-engramory","dsh-astrbot-ingress","dsh-dream-skin","dshmarket"]
pat=re.compile(r"openTab\(|toggleExpanded|openRightbar|setExpanded\(")
for pl in plugins:
    root=os.path.join(base,pl)
    shots=0
    for dirpath,_,files in os.walk(root):
        for fn in files:
            if not fn.endswith((".js",".mjs",".cjs")): continue
            p=os.path.join(dirpath,fn)
            try: s=open(p,encoding="utf-8",errors="ignore").read()
            except: continue
            for m in pat.finditer(s):
                if shots>=3: break
                print("==",pl,os.path.relpath(p,root),m.start())
                print(s[max(0,m.start()-200):m.start()+200].replace("\n"," "))
                shots+=1
