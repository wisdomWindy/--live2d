from PIL import Image, ImageDraw
import sys
src = r"D:\program\doubao\yunguolive2d\model\textures\yunguo_base.png"
box = tuple(int(v) for v in sys.argv[1:5])
out = sys.argv[5]
scale = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
step = int(sys.argv[7]) if len(sys.argv) > 7 else 50
im = Image.open(src).convert("RGBA").crop(box)
bg = Image.new("RGBA", im.size, (255, 245, 220, 255))
bg.alpha_composite(im)
if scale != 1.0:
    bg = bg.resize((int(bg.width*scale), int(bg.height*scale)), Image.LANCZOS)
d = ImageDraw.Draw(bg)
x0, y0, x1, y1 = box
xs = ((x0 + step - 1)//step)*step
for x in range(xs, x1, step):
    px = (x - x0) * scale
    d.line([(px, 0), (px, bg.height)], fill=(0, 120, 255, 255), width=1)
    if x % 100 == 0:
        d.text((px + 2, 2), str(x), fill=(0, 0, 180))
ys = ((y0 + step - 1)//step)*step
for y in range(ys, y1, step):
    py = (y - y0) * scale
    d.line([(0, py), (bg.width, py)], fill=(0, 120, 255, 255), width=1)
    if y % 100 == 0:
        d.text((2, py + 2), str(y), fill=(0, 0, 180))
bg.convert("RGB").save(out)
print("saved", out, bg.size)
