from PIL import Image, ImageDraw, ImageFont
p_new = r"docs/redesign/云果_官方风基础立绘_v2.png"
p_old = r"model/textures/yunguo_base.png"
p_ref = r"docs/redesign/ref_official_wiki.png"
im_new = Image.open(p_new); print("new", im_new.size, im_new.mode)
print("old", Image.open(p_old).size, Image.open(p_old).mode)
print("ref", Image.open(p_ref).size, Image.open(p_ref).mode)
H = 860
def fit(im, bg=(250,246,238)):
    im = im.convert("RGBA"); r = H/im.height; w = int(im.width*r)
    im = im.resize((w,H), Image.LANCZOS)
    c = Image.new("RGB",(w,H),bg); c.paste(im,(0,0),im); return c
a = fit(Image.open(p_old)); b = fit(Image.open(p_ref), (255,255,255)); c = fit(Image.open(p_new))
gap=36; top=86; W=a.width+b.width+c.width+gap*4
out = Image.new("RGB",(W,H+top+30),(255,255,255)); d=ImageDraw.Draw(out)
f = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 34)
x=gap
for img,label in [(a,"旧版（偏白皮肤·拟人少女）"),(b,"《星布谷地》官方云果"),(c,"新版 v2（官方毛绒狐形象）")]:
    out.paste(img,(x,top)); 
    tw=d.textlength(label,font=f); d.text((x+(img.width-tw)//2, 26), label, font=f, fill=(40,40,40)); x+=img.width+gap
out.save(r"docs/redesign/对比_旧版_官方_新版v2.png"); print("sheet", out.size)
