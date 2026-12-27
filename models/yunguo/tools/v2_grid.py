# -*- coding: utf-8 -*-
import os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files={
 "base": r"docs/redesign/云果_官方风基础立绘_v2.png",
 "01": r"docs/outfits/01_竹露园丁.png",
 "02": r"docs/outfits/02_苹果祭.png",
 "03": r"docs/outfits/03_炉边暖冬.png",
 "04": r"docs/outfits/04_星露夜话.png",
}
font=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 26)
for k,p in files.items():
    im=Image.open(os.path.join(ROOT,p)).convert("RGBA")
    bg=Image.new("RGB",im.size,(255,255,255)); bg.paste(im,(0,0),im)
    d=ImageDraw.Draw(bg)
    W,H=im.size
    for x in range(0,W,100):
        d.line([(x,0),(x,H)],fill=(0,140,255),width=1)
        d.text((x+3,3),str(x),font=font,fill=(0,80,200))
    for y in range(0,H,100):
        d.line([(0,y),(W,y)],fill=(0,140,255),width=1)
        d.text((3,y+3),str(y),font=font,fill=(0,80,200))
    out=os.path.join(ROOT,"tools","v2_work",k+"_grid.png")
    bg.save(out); print(out, bg.size)
