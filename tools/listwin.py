import ctypes, ctypes.wintypes as wt
u=ctypes.windll.user32
res=[]
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def cb(h,l):
    if u.IsWindowVisible(h):
        n=u.GetWindowTextLengthW(h)
        if n:
            b=ctypes.create_unicode_buffer(n+1); u.GetWindowTextW(h,b,n+1)
            pid=wt.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            res.append((h,b.value,pid.value))
    return True
u.EnumWindows(cb,0)
for r in res[:40]: print(r)
print("total", len(res))
