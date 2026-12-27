import ctypes, sys, time
user32 = ctypes.windll.user32

VK = {'ctrl': 0x11, 'shift': 0x10, 'alt': 0x12, 'enter': 0x0D, 'esc': 0x1B, 'tab': 0x09,
      'left': 0x25, 'up': 0x26, 'right': 0x27, 'down': 0x28, 'delete': 0x2E, 'back': 0x08,
      'home': 0x24, 'end': 0x23, 'f2': 0x71, 'f5': 0x74}

def kd(vk):
    user32.keybd_event(vk, 0, 0, 0)

def ku(vk):
    user32.keybd_event(vk, 0, 2, 0)

def tap(vk, n=1):
    for _ in range(n):
        kd(vk); time.sleep(0.03); ku(vk); time.sleep(0.05)

def chord(mod, vk):
    kd(VK.get(mod, mod)); time.sleep(0.04)
    tap(vk if isinstance(vk, int) else ord(vk.upper()))
    ku(VK.get(mod, mod)); time.sleep(0.06)

def code_of(k):
    if isinstance(k, int):
        return k
    if k in VK:
        return VK[k]
    return ord(k.upper())

def hotkey(*keys):
    codes = [code_of(k) for k in keys]
    for c in codes:
        kd(c); time.sleep(0.03)
    for c in reversed(codes):
        ku(c); time.sleep(0.02)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'paste':
        hotkey('ctrl', 'a'); time.sleep(0.1); hotkey('ctrl', 'v'); time.sleep(0.1)
    elif cmd == 'selall':
        hotkey('ctrl', 'a')
    elif cmd == 'key':
        for k in sys.argv[2:]:
            if k in VK:
                tap(VK[k])
            else:
                hotkey('ctrl', k) if k.startswith('ctrl+') else None
    elif cmd == 'enter':
        tap(0x0D)
    elif cmd == 'tab':
        tap(0x09)
    elif cmd == 'esc':
        tap(0x1B)
    elif cmd == 'down':
        tap(0x28, int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    elif cmd == 'hotkey':
        hotkey(*sys.argv[2:])