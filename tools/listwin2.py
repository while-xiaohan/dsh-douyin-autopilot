import ctypes, ctypes.wintypes as wt
u=ctypes.windll.user32
targets={8308,11984,20812,30884,31704}
res=[]
@ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
def cb(h,l):
    pid=wt.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value in targets:
        n=u.GetWindowTextLengthW(h); b=ctypes.create_unicode_buffer(n+1); u.GetWindowTextW(h,b,n+1)
        r=wt.RECT(); u.GetWindowRect(h, ctypes.byref(r))
        res.append((h,pid.value,b.value,u.IsWindowVisible(h),(r.left,r.top,r.right,r.bottom)))
    return True
u.EnumWindows(cb,0)
for r in res: print(r)
