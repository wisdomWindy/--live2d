from PIL import Image, ImageDraw
im = Image.open(r"docs/outfits/04_星露夜话.png").convert("RGBA")
bg = Image.new("RGBA", im.size, (235,235,235,255)); bg.alpha_composite(im)
x0,y0,x1,y1 = 240,20,960,820
c = bg.crop((x0,y0,x1,y1)).resize(((x1-x0)*2,(y1-y0)*2), Image.LANCZOS)
d = ImageDraw.Draw(c)
for x in range(0, im.size[0], 25):
    if x < x0 or x > x1: continue
    X=(x-x0)*2; d.line([(X,0),(X,c.size[1])], fill=(0,160,255,90), width=1)
    if x%50==0: d.text((X+3,3), str(x), fill=(0,0,180,255))
for y in range(0, im.size[1], 25):
    if y < y0 or y > y1: continue
    Y=(y-y0)*2; d.line([(0,Y),(c.size[0],Y)], fill=(0,160,255,90), width=1)
    if y%50==0: d.text((3,Y+3), str(y), fill=(0,0,180,255))
c.save(r"tools/v2_work/04_facegrid.png")
