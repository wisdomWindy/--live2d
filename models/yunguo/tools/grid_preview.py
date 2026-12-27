from PIL import Image, ImageDraw, ImageFont
import sys
src = r"D:\program\doubao\yunguolive2d\model\textures\yunguo_base.png"
out = sys.argv[1] if len(sys.argv) > 1 else r"D:\program\doubao\yunguolive2d\tools\grid_preview.png"
im = Image.open(src).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 245, 220, 255))
bg.alpha_composite(im)
d = ImageDraw.Draw(bg)
W, H = im.size
for x in range(0, W, 100):
    d.line([(x, 0), (x, H)], fill=(0, 120, 255, 140), width=1)
    d.text((x + 3, 4), str(x), fill=(0, 0, 160))
for y in range(0, H, 100):
    d.line([(0, y), (W, y)], fill=(0, 120, 255, 140), width=1)
    d.text((4, y + 3), str(y), fill=(0, 0, 160))
bg.convert("RGB").save(out)
print("saved", out, im.size)
