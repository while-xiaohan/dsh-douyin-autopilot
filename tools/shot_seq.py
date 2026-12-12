import ctypes, time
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
            if r.right-r.left>600: found.append((hwnd, buf.value, (r.left,r.top,r.right,r.bottom)))
        return True
    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found
t0=time.time()
for delay in (1.2, 2.2, 3.5, 6.0, 10.0):
    while time.time()-t0 < delay: time.sleep(0.05)
    f=find()
    if not f:
        print(f"[{delay}s] 没找到窗口"); continue
    hwnd,title,rect=f[0]
    img=ImageGrab.grab(bbox=rect, all_screens=True)
    out=rf"E:\AI\dafeiyu-douyin\logs\dsh-boot-{str(delay).replace('.','_')}.png"
    img.save(out)
    print(f"[{delay}s] {title} {rect} -> {out}")
