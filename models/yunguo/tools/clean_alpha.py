# -*- coding: utf-8 -*-
"""remove-image-background 结果清理：剥离与透明区连通的外圈白/浅色描边（flood），再轻度羽化+杂点清理"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def peel_halo(im, brute=215, sat=48):
    a = np.array(im.convert("RGBA"))
    rgb = a[..., :3].astype(int); al = a[..., 3]
    mx = rgb.max(2); mn = rgb.min(2)
    whitish = (mn >= brute) & ((mx - mn) <= sat)
    opaque = al > 0
    # 与透明相邻的白像素为种子，在白像素内部做连通扩张
    transparent = ~opaque
    near_t = ndi.binary_dilation(transparent, iterations=2)
    seed = whitish & opaque & near_t
    lab, n = ndi.label(whitish & opaque)
    labels = np.unique(lab[seed]); labels = labels[labels > 0]
    halo = np.isin(lab, labels)
    if halo.any():
        halo = ndi.binary_dilation(halo, iterations=1) & opaque
    a[halo, 3] = 0
    # 去掉孤立碎点
    lab2, n2 = ndi.label(a[..., 3] > 30)
    sizes = ndi.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s >= 200]
    a[~np.isin(lab2, keep), 3] = 0
    return Image.fromarray(a, "RGBA"), int(halo.sum())

if __name__ == "__main__":
    for tag, p in [("03", r"docs/outfits/03_炉边暖冬.png"), ("04", r"docs/outfits/04_星露夜话.png")]:
        im = Image.open(p); res, n = peel_halo(im); res.save(p); print(tag, "peeled px", n, res.getbbox())
        c = res.crop((120, 20, 620, 420)); bg = Image.new("RGB", c.size, (40, 60, 90)); bg.paste(c, (0, 0), c); bg.save(fr"tools/v2_work/{tag}_edge_dark4.png")
    im = Image.open(r"docs/outfits/04_星露夜话.png"); c = im.crop((1040, 900, 1373, 1500)); bg = Image.new("RGB", c.size, (40, 60, 90)); bg.paste(c, (0, 0), c); bg.save(r"tools/v2_work/04_tassel_dark4.png")
