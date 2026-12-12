import time, subprocess, ctypes
from ctypes import wintypes
from PIL import ImageGrab
user32 = ctypes.windll.user32
def find():
    found=[]
    def cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd): return True
        n=user32.GetWindowTextLengthW(hwnd)
        if n==0: return True
        buf=ctypes.create_unicode_buffer(n+1)
        user32.GetWindowTextW(hwnd, buf, n+1)
        if "DeepSeek Harness" in buf.value:
            r=wintypes.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right-r.left>600: found.append((hwnd, (r.left,r.top,r.right,r.bottom)))
        return True
    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found
subprocess.Popen([r"E:\AI\DeepSeek\DeepSeek Harness.exe"])
t0=time.time()
while time.time()-t0<45:
    if find(): break
    time.sleep(0.08)
tappear=time.time()
t0=time.time()
rows=[]
i=0
while time.time()-t0 < 3.4:
    f=find()
    if not f: time.sleep(0.05); continue
    hwnd,(l,t,r,b)=f[0]
    img=ImageGrab.grab(bbox=(l,t,r,b))
    w,h=img.size
    g=img.convert("L")
    left=g.crop((10,int(h*0.4),40,int(h*0.6))); lavg=sum(left.getdata())/max(1,left.width*left.height)
    right=g.crop((int(w*0.8),int(h*0.3),w-40,int(h*0.75))); ravg=sum(right.getdata())/max(1,right.width*right.height)
    i+=1
    rows.append((round(time.time()-tappear,2), round(lavg,0), round(ravg,0)))
    if ravg>190 and lavg<120:
        img.save(rf"E:\AI\dafeiyu-douyin\logs\flash-{i}.png")
    time.sleep(0.06)
print("t(出现后秒), 左侧亮度, 右侧亮度")
for row in rows: print(row)
print("疑似右栏出现:", [x for x in rows if x[2]>190 and x[1]<120])
