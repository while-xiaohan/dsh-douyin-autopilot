import time, subprocess, ctypes
from ctypes import wintypes
from PIL import Image
user32=ctypes.windll.user32; gdi32=ctypes.windll.gdi32
class BIH(ctypes.Structure):
    _fields_=[("biSize",wintypes.DWORD),("biWidth",wintypes.LONG),("biHeight",wintypes.LONG),("biPlanes",wintypes.WORD),("biBitCount",wintypes.WORD),("biCompression",wintypes.DWORD),("biSizeImage",wintypes.DWORD),("biXPelsPerMeter",wintypes.LONG),("biYPelsPerMeter",wintypes.LONG),("biClrUsed",wintypes.DWORD),("biClrImportant",wintypes.DWORD)]
def find():
    found=[]
    def cb(hwnd,lparam):
        if not user32.IsWindowVisible(hwnd): return True
        n=user32.GetWindowTextLengthW(hwnd)
        if n==0: return True
        b=ctypes.create_unicode_buffer(n+1); user32.GetWindowTextW(hwnd,b,n+1)
        if "DeepSeek Harness" in b.value:
            r=wintypes.RECT(); user32.GetWindowRect(hwnd,ctypes.byref(r))
            if r.right-r.left>600: found.append((hwnd,(r.left,r.top,r.right,r.bottom)))
        return True
    user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool,wintypes.HWND,wintypes.LPARAM)(cb),0)
    return found
def grab(hwnd,rect):
    w,h=rect[2]-rect[0],rect[3]-rect[1]
    hdc=user32.GetWindowDC(hwnd); mdc=gdi32.CreateCompatibleDC(hdc); bmp=gdi32.CreateCompatibleBitmap(hdc,w,h)
    gdi32.SelectObject(mdc,bmp); user32.PrintWindow(hwnd,mdc,2)
    bi=BIH(); bi.biSize=ctypes.sizeof(BIH); bi.biWidth=w; bi.biHeight=-h; bi.biPlanes=1; bi.biBitCount=32
    buf=ctypes.create_string_buffer(w*h*4); gdi32.GetDIBits(mdc,bmp,0,h,buf,ctypes.byref(bi),0)
    img=Image.frombuffer("RGBA",(w,h),buf,"raw","BGRA",0,1).convert("RGB")
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd,hdc)
    return img
subprocess.Popen([r"E:\AI\DeepSeek\DeepSeek Harness.exe"])
t0=time.time()
while time.time()-t0<45:
    if find(): break
    time.sleep(0.06)
tappear=time.time(); t0=time.time(); rows=[]
while time.time()-t0<4.6:
    f=find()
    if not f: time.sleep(0.04); continue
    hwnd,rect=f[0]
    img=grab(hwnd,rect); g=img.convert("L"); w,h=g.size
    l=g.crop((0,int(h*0.35),24,int(h*0.65))); la=sum(l.getdata())/max(1,l.width*l.height)
    r=g.crop((int(w*0.82),int(h*0.25),w-30,int(h*0.8))); ra=sum(r.getdata())/max(1,r.width*r.height)
    t=round(time.time()-tappear,2); rows.append((t,round(la),round(ra)))
    if ra>200 and la<120:
        img.save(rf"E:\AI\dafeiyu-douyin\logs\sus-{int(t*100)}.png")
    time.sleep(0.04)
for row in rows: print(row)
print("疑似右栏:", [x for x in rows if x[2]>200 and x[1]<120])
