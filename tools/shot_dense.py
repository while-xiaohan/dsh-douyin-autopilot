import os, time, subprocess, ctypes
from ctypes import wintypes
from PIL import ImageGrab, Image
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
print("窗口出现 %.1fs" % (time.time()-t0))
t0=time.time()
shots=[]
idx=0
while time.time()-t0 < 4.2:
    f=find()
    if f:
        hwnd, rect=f[0]
        try: user32.SetForegroundWindow(hwnd)
        except Exception: pass
        img=ImageGrab.grab(bbox=rect, all_screens=True)
        idx+=1
        # 右侧 22% 区域的亮度：面板是浅灰白，壁纸是照片
        w,h=img.size
        region=img.crop((int(w*0.78), int(h*0.15), w-60, int(h*0.85))).convert("L")
        avg=sum(region.getdata())/ (region.width*region.height)
        shots.append((round(time.time()-t0,2), round(avg,1)))
        if avg>170:
            img.save(rf"E:\AI\dafeiyu-douyin\logs\flash-{idx}.png")
    time.sleep(0.1)
print("采样点：", shots)
print("疑似右栏出现的帧：", [s for s in shots if s[1]>170])
