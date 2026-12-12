import ctypes, ctypes.wintypes as wt
from PIL import Image
u=ctypes.windll.user32
g=ctypes.windll.gdi32
def find(title="DeepSeek Harness"):
    res=[]
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, l):
        if u.IsWindowVisible(h):
            n=u.GetWindowTextLengthW(h)
            if n:
                buf=ctypes.create_unicode_buffer(n+1)
                u.GetWindowTextW(h, buf, n+1)
                if title in buf.value: res.append((h, buf.value))
        return True
    u.EnumWindows(cb, 0)
    return res
hs=[(656576,"DeepSeek Harness")]
print(hs)
h=hs[0][0]
r=wt.RECT(); u.GetWindowRect(h, ctypes.byref(r))
w=r.right-r.left; hh=r.bottom-r.top
hdc=u.GetWindowDC(h)
mem=g.CreateCompatibleDC(hdc)
bmp=g.CreateCompatibleBitmap(hdc, w, hh)
g.SelectObject(mem, bmp)
u.PrintWindow(h, mem, 2)
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_=[("biSize",wt.DWORD),("biWidth",ctypes.c_long),("biHeight",ctypes.c_long),("biPlanes",wt.WORD),("biBitCount",wt.WORD),("biCompression",wt.DWORD),("biSizeImage",wt.DWORD),("biXPelsPerMeter",ctypes.c_long),("biYPelsPerMeter",ctypes.c_long),("biClrUsed",wt.DWORD),("biClrImportant",wt.DWORD)]
bi=BITMAPINFOHEADER(); bi.biSize=ctypes.sizeof(BITMAPINFOHEADER); bi.biWidth=w; bi.biHeight=-hh; bi.biPlanes=1; bi.biBitCount=32; bi.biCompression=0
buf=ctypes.create_string_buffer(w*hh*4)
g.GetDIBits(mem, bmp, 0, hh, buf, ctypes.byref(bi), 0)
img=Image.frombuffer("RGBA",(w,hh),buf,"raw","BGRA",0,1)
img.convert("RGB").save(r"E:\AI\dafeiyu-douyin\logs\dsh-after-patch.png")
print("saved", w, hh)

