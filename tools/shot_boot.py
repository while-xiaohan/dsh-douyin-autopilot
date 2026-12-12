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
            if r.right-r.left>600: found.append((hwnd, (r.left,r.top,r.right,r.bottom)))
        return True
    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found
import subprocess
subprocess.Popen([r"E:\AI\DeepSeek\DeepSeek Harness.exe"])
t0=time.time()
win=None
while time.time()-t0<40:
    f=find()
    if f: win=f[0]; break
    time.sleep(0.1)
if not win:
    print("没起来"); raise SystemExit
print("窗口出现 at %.1fs" % (time.time()-t0))
t0=time.time()
for delay in (0.35, 0.8, 1.3, 2.0, 3.2, 7.0):
    while time.time()-t0<delay: time.sleep(0.03)
    f=find()
    if not f: continue
    hwnd, rect=f[0]
    user32.ShowWindow(hwnd, 5); user32.SetForegroundWindow(hwnd)
    time.sleep(0.12)
    ImageGrab.grab(bbox=rect, all_screens=True).save(rf"E:\AI\dafeiyu-douyin\logs\boot-{str(delay).replace('.','_')}.png")
    print("拍下 +%.2fs" % delay)
