import ctypes, sys, time
user32 = ctypes.windll.user32

def move(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)

def wheel(x, y, delta, times=1):
    move(x, y)
    for _ in range(times):
        user32.mouse_event(0x0800, 0, 0, ctypes.c_uint(delta), 0)
        time.sleep(0.08)

def drag(x1, y1, x2, y2, steps=16, hold=0.12):
    steps = int(steps)
    move(x1, y1)
    time.sleep(hold)
    user32.mouse_event(2, 0, 0, 0, 0)
    time.sleep(hold)
    for i in range(1, steps + 1):
        x = x1 + (x2 - x1) * i / steps
        y = y1 + (y2 - y1) * i / steps
        user32.SetCursorPos(int(round(x)), int(round(y)))
        time.sleep(0.02)
    time.sleep(0.15)
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.15)

def click(x, y):
    move(x, y)
    time.sleep(0.08)
    user32.mouse_event(2, 0, 0, 0, 0)
    time.sleep(0.06)
    user32.mouse_event(4, 0, 0, 0, 0)

def dclick(x, y):
    click(x, y)
    time.sleep(0.06)
    click(x, y)

if __name__ == "__main__":
    cmd = sys.argv[1]
    args = [float(a) for a in sys.argv[2:]]
    if cmd == "drag":
        drag(*args)
    elif cmd == "click":
        click(*args)
    elif cmd == "dclick":
        dclick(*args)
    elif cmd == "wheel":
        wheel(int(args[0]), int(args[1]), int(args[2]), int(args[3]) if len(args) > 3 else 1)