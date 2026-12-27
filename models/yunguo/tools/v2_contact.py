from PIL import Image, ImageDraw, ImageFont
import os
ROOT = r"D:\program\doubao\yunguolive2d"
items = [("基础·云果", r"docs\redesign\云果_官方风基础立绘_v2.png"),
         ("01 竹露园丁", r"docs\outfits\01_竹露园丁.png"),
         ("02 苹果祭", r"docs\outfits\02_苹果祭.png"),
         ("03 炉边暖冬", r"docs\outfits\03_炉边暖冬.png"),
         ("04 星露夜话", r"docs\outfits\04_星露夜话.png")]
cw, ch, pad, top = 620, 700, 24, 64
W = pad + 5*(cw+pad); H = 64 + ch + pad + 40
sheet = Image.new("RGB", (W, H), (250, 246, 238))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 26)
small = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22)
d.text((pad+10, 14), "星布谷地·云果  —  v2 官方毛绒狐形象  基础立绘 + 4 套换装（Live2D 分层母版）", fill=(70,50,35), font=font)
for i,(name,rel) in enumerate(items):
    im = Image.open(os.path.join(ROOT, rel)).convert("RGBA")
    im.thumbnail((cw, ch), Image.LANCZOS)
    x = pad + i*(cw+pad) + (cw-im.width)//2
    y = top + (ch-im.height)//2
    sheet.paste(im, (x,y), im)
    d.rectangle([pad+i*(cw+pad), top, pad+i*(cw+pad)+cw, top+ch], outline=(225,214,196))
    d.text((pad+i*(cw+pad)+12, top+ch+10), name, fill=(60,45,35), font=small)
out = os.path.join(ROOT, "docs", "redesign", "v2_五套总览.png")
sheet.save(out); print(out, sheet.size)
