"""在屏幕截图中定位 Windows 强调色（蓝色）按钮并点击其中心。
用法: python click_blue.py [--dry] [--minx N --maxx N --miny N --maxy N]
"""
import sys, time, ctypes
from PIL import ImageGrab
import numpy as np
from scipy import ndimage as ndi

args = sys.argv[1:]
dry = "--dry" in args
minx, maxx, miny, maxy = 0, 99999, 0, 99999
for k, flag in enumerate(args):
    if flag == "--minx": minx = int(args[k + 1])
    if flag == "--maxx": maxx = int(args[k + 1])
    if flag == "--miny": miny = int(args[k + 1])
    if flag == "--maxy": maxy = int(args[k + 1])

img = ImageGrab.grab()
a = np.asarray(img.convert("RGB")).astype(int)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
mask = (B > 150) & (R < 70) & (G > 70) & (G < 160) & (B - G > 50)
mask[:miny, :] = False; mask[maxy:, :] = False
mask[:, :minx] = False; mask[:, maxx:] = False
lab, n = ndi.label(mask)
best = None
for i in range(1, n + 1):
    ys, xs = np.where(lab == i)
    if len(ys) < 600:
        continue
    w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    fill = len(ys) / (w * h)
    if w < 50 or h < 18 or fill < 0.55:
        continue
    print(f"cand px={len(ys)} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()}) fill={fill:.2f}")
    if best is None or len(ys) > best[0]:
        best = (len(ys), xs.min(), ys.min(), xs.max(), ys.max())
if best is None:
    print("NO_BLUE_BUTTON")
    sys.exit(1)
cx = (best[1] + best[3]) // 2
cy = (best[2] + best[4]) // 2
print(f"CLICK {cx} {cy}")
if not dry:
    ctypes.windll.user32.SetCursorPos(int(cx), int(cy))
    time.sleep(0.2)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    time.sleep(0.08)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)