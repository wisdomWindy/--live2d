# -*- coding: utf-8 -*-
"""去除设定图纯色底 → 透明底立绘 + 带坐标网格的预览图
输入: docs/outfits/0X_*.png (纯色米黄底)
输出: tools/outfit_work/0X/base.png (RGBA 透明底)
      tools/outfit_work/0X/grid.png (100px 网格坐标预览，白底)
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "docs", "outfits")
WORK = os.path.join(ROOT, "tools", "outfit_work")

FILES = ["01_竹露园丁.png", "02_苹果祭.png", "03_炉边暖冬.png", "04_星露夜话.png"]


def cut_bg(path):
    im = Image.open(path).convert("RGB")
    a = np.array(im).astype(np.float32)
    H, W = a.shape[:2]
    # 背景色：四角 20x20 区域中位数
    corners = np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3),
                              a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)])
    bgc = np.median(corners, axis=0)
    dist = np.sqrt(((a - bgc) ** 2).sum(axis=2))
    bg_like = dist < 22
    # 只把与画布边缘连通的背景变透明（保护衣服里的奶白色区域）
    lab, n = ndi.label(bg_like)
    border_ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border_ids))
    alpha = np.where(bg, 0.0, 255.0)
    # 边缘 1~2px 半透明过渡
    band = ndi.binary_dilation(bg, iterations=2) & (~bg)
    soft = np.clip((dist - 8) / 22.0, 0, 1) * 255
    alpha = np.where(band, soft, alpha)
    out = np.dstack([np.array(im), alpha.astype(np.uint8)])
    return Image.fromarray(out, "RGBA")


def grid_preview(im, out_path, step=100, bg=(255, 250, 240)):
    W, H = im.size
    canvas = Image.new("RGB", (W, H), bg)
    canvas.paste(im, (0, 0), im)
    d = ImageDraw.Draw(canvas)
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(90, 140, 230), width=1)
        d.text((x + 2, 2), str(x), fill=(0, 0, 150))
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(90, 140, 230), width=1)
        d.text((2, y + 2), str(y), fill=(0, 0, 150))
    canvas.save(out_path)


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    for f in FILES:
        tag = f[:2]
        d = os.path.join(WORK, tag)
        os.makedirs(d, exist_ok=True)
        im = cut_bg(os.path.join(SRC_DIR, f))
        im.save(os.path.join(d, "base.png"))
        grid_preview(im, os.path.join(d, "grid.png"))
        print(tag, f, "bbox", im.getbbox())