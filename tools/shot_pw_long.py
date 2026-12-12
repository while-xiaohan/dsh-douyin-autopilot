"""启动 DSH 并连续 14 秒截帧，判断右侧栏是否出现（面板亮、壁纸暗）。

用法：python shot_pw_long.py [时长秒]
输出：每帧 (t, 左侧亮度, 右侧亮度, 右侧亮点占比)
"""
import sys
import time
import subprocess
import ctypes
from ctypes import wintypes
from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 14.0
INTERVAL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.08


class BIH(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
    ]


def find():
    found = []

    def cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        b = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, b, n + 1)
        if "DeepSeek Harness" in b.value:
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left > 600:
                found.append((hwnd, (r.left, r.top, r.right, r.bottom)))
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found


def grab(hwnd, rect):
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)
    bi = BIH()
    bi.biSize = ctypes.sizeof(BIH)
    bi.biWidth = w
    bi.biHeight = -h
    bi.biPlanes = 1
    bi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return img


subprocess.Popen([r"E:\AI\DeepSeek\DeepSeek Harness.exe"])
t0 = time.time()
while time.time() - t0 < 60:
    if find():
        break
    time.sleep(0.05)

appear = time.time()
time.sleep(0.3)  # 让第一帧不是白屏
rows = []
while time.time() - appear < DURATION:
    f = find()
    if not f:
        time.sleep(0.05)
        continue
    hwnd, rect = f[0]
    img = grab(hwnd, rect)
    g = img.convert("L")
    w, h = g.size
    left = g.crop((0, int(h * 0.35), 24, int(h * 0.65)))
    la = sum(left.getdata()) / max(1, left.width * left.height)
    right = g.crop((int(w * 0.80), int(h * 0.25), w - 30, int(h * 0.80)))
    ra = sum(right.getdata()) / max(1, right.width * right.height)
    bright = sum(1 for px in right.getdata() if px > 170) / max(1, right.width * right.height)
    t = round(time.time() - appear, 2)
    rows.append((t, round(la), round(ra), round(bright, 3)))
    if bright > 0.25:
        img.save(rf"E:\AI\dafeiyu-douyin\logs\bootlong-{int(t * 100)}.png")
    time.sleep(INTERVAL)

for row in rows:
    print(row)
sus = [r for r in rows if r[3] > 0.25]
print("右侧疑似有面板的帧数:", len(sus), sus[:10])
