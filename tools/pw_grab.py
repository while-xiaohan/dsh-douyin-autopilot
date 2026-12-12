import ctypes, time
from ctypes import wintypes
from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]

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
            if r.right-r.left>600: found.append((hwnd,(r.left,r.top,r.right,r.bottom)))
        return True
    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return found

def grab(hwnd, rect):
    w,h = rect[2]-rect[0], rect[3]-rect[1]
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    ok = user32.PrintWindow(hwnd, mdc, 2)
    bi = BITMAPINFOHEADER(); bi.biSize=ctypes.sizeof(BITMAPINFOHEADER); bi.biWidth=w; bi.biHeight=-h
    bi.biPlanes=1; bi.biBitCount=32; bi.biCompression=0
    buf = ctypes.create_string_buffer(w*h*4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer("RGBA", (w,h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd, hdc)
    return ok, img

f=find(); hwnd,rect=f[0]
ok,img=grab(hwnd,rect)
print("PrintWindow ok:", ok, img.size)
img.save(r"E:\AI\dafeiyu-douyin\logs\pw_test.png")
