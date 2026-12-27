import ctypes, sys
from ctypes import wintypes

user32 = ctypes.windll.user32

def enum():
    out = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            cls = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, cls, 256)
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            out.append((hwnd, pid.value, cls.value, buf.value, r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    user32.EnumWindows(cb, 0)
    return out

if __name__ == "__main__":
    flt = sys.argv[1] if len(sys.argv) > 1 else None
    for h, pid, cls, title, x, y, w, hh in enum():
        if flt and flt.lower() not in (cls + " " + title).lower():
            continue
        print(h, pid, cls, repr(title), x, y, w, hh)