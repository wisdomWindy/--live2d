# -*- coding: utf-8 -*-
"""
云果 05 配饰图鉴（2047x1152）→ 去底 → 8 件配饰分层 PSD + 独立 PNG
输出: model/outfits/accessories/yunguo_accessories_layers.psd + parts/*.png
      tools/outfit_work/05/sheet.png
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "docs", "outfits", "05_配饰图鉴.png")
OUT_DIR = os.path.join(ROOT, "model", "outfits", "accessories")
PARTS = os.path.join(OUT_DIR, "parts")
WORK = os.path.join(ROOT, "tools", "outfit_work", "05")

NAMES = [
    "leaf_hairclip", "apple_bow", "straw_hat", "fox_mask",
    "bamboo_basket", "star_bell_tail_ring", "bamboo_lantern", "apple_smoothie_charm",
]
CN_NAMES = ["竹叶发夹", "红苹果蝴蝶结", "草编小斗笠", "白底红纹狐狸面具",
            "藤编小竹篮", "星铃尾环", "竹编小灯笼", "苹果冰沙杯挂饰"]


def main():
    os.makedirs(PARTS, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    im = Image.open(SRC).convert("RGB")
    W, H = im.size
    a = np.array(im).astype(np.int32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]

    # 角落背景色
    cs = np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3),
                         a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)])
    bg = np.median(cs, axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))

    white = (B >= 236) & (G >= 236) & (R >= 232)
    shadowlike = (R > 205) & (G > 180) & (B > 155) & (B < 236) & (R - B < 80) & (R - G < 45)
    passable = ((dist < 42) & ~white) | shadowlike

    # 从四边做受限泛洪得到背景区
    bgmask = np.zeros((H, W), bool)
    dq = deque()
    for x in range(W):
        for y in (0, H - 1):
            if passable[y, x] and not bgmask[y, x]:
                bgmask[y, x] = True
                dq.append((y, x))
    for y in range(H):
        for x in (0, W - 1):
            if passable[y, x] and not bgmask[y, x]:
                bgmask[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and not bgmask[ny, nx] and passable[ny, nx]:
                bgmask[ny, nx] = True
                dq.append((ny, nx))

    M = ~bgmask
    # 第二轮：从背景区向外吞掉配饰的暖色投影（R 195..240 / G 160..205 / B 135..180 的暖棕浅影）
    shadow2 = ((R >= 192) & (R <= 242) & (G >= 156) & (G <= 212) & (B >= 132) & (B <= 186) &
               (R - G >= 18) & (G - B >= 16) & (R - B <= 98))
    seed = ndi.binary_dilation(bgmask, iterations=2) & shadow2 & M
    if seed.any():
        lab2, _ = ndi.label(shadow2 & M)
        ids = np.unique(lab2[seed])
        ids = ids[ids > 0]
        shrink = np.isin(lab2, ids)
        M = M & ~shrink
        print("shadow pixels removed:", int(shrink.sum()))
    # 轻微收边：去掉孤立 1px 噪点，再做闭运算合并同一配饰的分离部件
    M = ndi.binary_opening(M, iterations=1)
    Md = ndi.binary_dilation(M, iterations=6)
    lab, n = ndi.label(Md)
    sizes = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s > 3000]
    comps = []
    for cid in keep:
        cm = (lab == cid) & M
        ys, xs = np.where(cm)
        if len(xs) == 0:
            continue
        comps.append({"id": cid, "mask": cm, "cx": float(xs.mean()), "cy": float(ys.mean()),
                      "area": int(cm.sum()), "bbox": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))})
    print(f"components kept: {len(comps)} (raw {n})")
    for c in comps:
        print(f"  id={c['id']} area={c['area']} center=({c['cx']:.0f},{c['cy']:.0f}) bbox={c['bbox']}")

    if len(comps) != 8:
        print("WARN: component count != 8, trying larger dilation")
        Md = ndi.binary_dilation(M, iterations=12)
        lab, n = ndi.label(Md)
        sizes = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
        comps = []
        for i, s in enumerate(sizes):
            if s > 6000:
                cm = (lab == (i + 1)) & M
                ys, xs = np.where(cm)
                comps.append({"id": i + 1, "mask": cm, "cx": float(xs.mean()), "cy": float(ys.mean()),
                              "area": int(cm.sum()), "bbox": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))})
        print(f"components kept after retry: {len(comps)}")

    # 排序：按行（y 中位数分两行）再按 x
    ymid = np.median([c["cy"] for c in comps])
    comps.sort(key=lambda c: (0 if c["cy"] < ymid else 1, c["cx"]))
    assert len(comps) == len(NAMES), f"expect 8 got {len(comps)}"

    # 生成 RGBA（羽化 alpha 边缘 1px）
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
    for old in os.listdir(PARTS):
        if old.endswith(".png"):
            os.remove(os.path.join(PARTS, old))
    for c, name, cn in zip(comps, NAMES, CN_NAMES):
        rgba = np.zeros((H, W, 4), np.uint8)
        rgba[..., :3] = a.astype(np.uint8)
        rgba[..., 3][c["mask"]] = 255
        # 边缘 1px 半透明：mask 外包一层按到前景的距离做渐隐
        edge = ndi.binary_dilation(c["mask"], iterations=1) & ~c["mask"]
        rgba[..., 3][edge] = 110
        out = Image.fromarray(rgba, "RGBA")
        bbox = out.getbbox()
        layer = out.crop(bbox)
        PixelLayer.frompil(layer, psd, name=name, top=bbox[1], left=bbox[0])
        out.save(os.path.join(PARTS, name + ".png"))
        print(f"  {name:<22} {cn} bbox={bbox} px={c['area']}")

    psd_path = os.path.join(OUT_DIR, "yunguo_accessories_layers.psd")
    psd.save(psd_path)
    print("saved", psd_path, os.path.getsize(psd_path) // 1024, "KB")

    # 自检拼版
    cols, cell = 4, 360
    rows = 2
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 24)), (246, 246, 246))
    d = ImageDraw.Draw(sheet)
    for i, (name, cn) in enumerate(zip(NAMES, CN_NAMES)):
        img = Image.open(os.path.join(PARTS, name + ".png")).convert("RGBA")
        bb = img.getbbox()
        if bb:
            img = img.crop(bb)
        bg = Image.new("RGBA", img.size, (235, 235, 235, 255))
        dd = ImageDraw.Draw(bg); s = 24
        for yy in range(0, img.height, s):
            for xx in range(0, img.width, s):
                if (xx // s + yy // s) % 2 == 0:
                    dd.rectangle([xx, yy, xx + s - 1, yy + s - 1], fill=(208, 208, 208, 255))
        bg.alpha_composite(img)
        bg.thumbnail((cell - 8, cell - 8))
        x, y = (i % cols) * cell, (i // cols) * (cell + 24)
        sheet.paste(bg.convert("RGB"), (x + 4, y + 22))
        d.text((x + 6, y + 4), f"{name}  ({c_ascii(cn)})", fill=(20, 20, 20))
    sheet.save(os.path.join(WORK, "sheet.png"))
    print("sheet saved")


def c_ascii(s):
    try:
        s.encode("ascii")
        return s
    except Exception:
        return "cn"


if __name__ == "__main__":
    main()