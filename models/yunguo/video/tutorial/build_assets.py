# -*- coding: utf-8 -*-
"""Render fresh live-model assets for the Yun Guo Live2D tutorial video."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AL2D = r"D:\program\doubao\mianduoli\tools\vendor\Al2d"
sys.path.insert(0, AL2D)
from al2d import l2dcore  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
VTS = os.path.join(ROOT, "model", "vts")
ITEMS_DIR = os.path.join(VTS, "items")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def render_white(model, textures, pose=None, region=(0, 0, 1373, 1717), scale=1.0):
    if pose:
        model.pose(pose)
    else:
        model.reset()
    img = l2dcore.render(model, textures, background=(255, 255, 255), scale=scale, region=region)
    if not isinstance(img, Image.Image):
        img = Image.fromarray(img)
    return img.convert("RGB")


def white_to_alpha(img, crop=True, pad=8):
    """Remove the white studio background connected to the border."""
    rgb = np.array(img.convert("RGB"))
    h, w = rgb.shape[:2]
    ff = rgb.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if rgb[seed[1], seed[0]].min() > 238:
            cv2.floodFill(ff, mask, seed, (255, 0, 255), (9, 9, 9), (9, 9, 9), flags)
    bg = mask[1:-1, 1:-1] > 0
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # soften the 1px edge
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.6)
    out = np.dstack([rgb, alpha])
    im = Image.fromarray(out, "RGBA")
    if crop:
        bbox = im.getbbox()
        if bbox:
            x0, y0, x1, y1 = bbox
            im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)))
    return im


def load_model(name):
    d = os.path.join(VTS, name)
    m = l2dcore.Model(os.path.join(d, name + ".moc3"))
    tex = l2dcore.load_textures(os.path.join(d, name + ".model3.json"))
    return m, tex


def build_base_and_outfits():
    names = ["yunguo", "yunguo_01", "yunguo_02", "yunguo_03", "yunguo_04"]
    labels = ["基础版 云果", "01 竹露园丁", "02 苹果祭", "03 炉边暖冬", "04 星露夜话"]
    cutouts = []
    for name in names:
        m, tex = load_model(name)
        img = render_white(m, tex)
        cut = white_to_alpha(img)
        cutouts.append(cut)
        if name == "yunguo":
            cut.save(os.path.join(ASSETS, "yunguo_base.png"))

    # overview board, 5 columns on warm white
    W, H = 3200, 900
    board = Image.new("RGB", (W, H), (255, 250, 242))
    d = ImageDraw.Draw(board)
    d.text((34, 22), "星布谷地 · 云果  ——  基础版 + 4 套换装（VTube Studio 独立模型）", font=font(34, True), fill=(66, 45, 33))
    col_w = (W - 40) // 5
    for i, (cut, label) in enumerate(zip(cutouts, labels)):
        x0 = 20 + i * col_w
        d.rounded_rectangle((x0 + 10, 88, x0 + col_w - 10, 842), 24, fill=(255, 255, 255), outline=(240, 214, 188), width=3)
        ch = cut.copy()
        ch.thumbnail((col_w - 60, 690), Image.LANCZOS)
        px = x0 + (col_w - ch.width) // 2
        py = 110 + (690 - ch.height) // 2
        board.paste(ch, (px, py), ch)
        bb = d.textbbox((0, 0), label, font=font(28, True))
        d.text((x0 + (col_w - (bb[2] - bb[0])) // 2, 852), label, font=font(28, True), fill=(66, 45, 33))
    board.save(os.path.join(ASSETS, "outfits_overview.png"), "PNG")


def build_expressions():
    m, tex = load_model("yunguo")
    exps = [
        ("normal", "正常"),
        ("smile", "微笑"),
        ("blink", "眨眼"),
        ("surprised", "惊讶"),
        ("shy", "害羞"),
        ("wink", "眨眼笑"),
        ("think", "思考"),
        ("sleepy", "困倦"),
    ]
    cell_w, cell_h = 430, 360
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cols * cell_w + 24, rows * cell_h + 24), (255, 250, 242))
    d = ImageDraw.Draw(sheet)
    region = (190, 240, 1080, 860)
    for i, (eid, zh) in enumerate(exps):
        if eid == "normal":
            vals = {}
        else:
            ep = os.path.join(VTS, "yunguo", "expressions", f"expr_{eid}.exp3.json")
            vals = {p["Id"]: p["Value"] for p in json.load(open(ep, encoding="utf-8"))["Parameters"]}
        img = render_white(m, tex, pose=vals, region=region, scale=1.0)
        # fit into cell (with label strip)
        img = img.resize((cell_w - 26, int(img.height * (cell_w - 26) / img.width)), Image.LANCZOS)
        cx = 12 + (i % cols) * cell_w
        cy = 12 + (i // cols) * cell_h
        d.rounded_rectangle((cx + 6, cy + 6, cx + cell_w - 6, cy + cell_h - 6), 22,
                            fill=(255, 255, 255), outline=(240, 214, 188), width=2)
        pic = img.crop((0, 0, img.width, min(img.height, cell_h - 72)))
        sheet.paste(pic, (cx + 13, cy + 12))
        label = f"{zh}  ·  {eid}"
        bb = d.textbbox((0, 0), label, font=font(25, True))
        d.text((cx + (cell_w - (bb[2] - bb[0])) // 2, cy + cell_h - 54), label, font=font(25, True), fill=(66, 45, 33))
    sheet.save(os.path.join(ASSETS, "expression_grid.png"), "PNG")


def build_items_grid():
    items = sorted(f for f in os.listdir(ITEMS_DIR) if f.lower().endswith(".png"))
    cols = 6
    rows = (len(items) + cols - 1) // cols
    cell_w, cell_h = 190, 170
    sheet = Image.new("RGB", (cols * cell_w + 24, rows * cell_h + 24), (255, 250, 242))
    d = ImageDraw.Draw(sheet)
    for i, fn in enumerate(items):
        cx = 12 + (i % cols) * cell_w
        cy = 12 + (i // cols) * cell_h
        d.rounded_rectangle((cx + 5, cy + 5, cx + cell_w - 5, cy + cell_h - 5), 18,
                            fill=(255, 255, 255), outline=(240, 214, 188), width=2)
        im = Image.open(os.path.join(ITEMS_DIR, fn)).convert("RGBA")
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        im.thumbnail((cell_w - 50, cell_h - 64), Image.LANCZOS)
        sheet.paste(im, (cx + (cell_w - im.width) // 2, cy + 16), im)
        label = os.path.splitext(fn)[0]
        fnt = font(20, True)
        tbb = d.textbbox((0, 0), label, font=fnt)
        d.text((cx + (cell_w - (tbb[2] - tbb[0])) // 2, cy + cell_h - 38), label, font=fnt, fill=(66, 45, 33))
    sheet.save(os.path.join(ASSETS, "items_grid.png"), "PNG")


def main():
    os.makedirs(ASSETS, exist_ok=True)
    build_base_and_outfits()
    build_expressions()
    build_items_grid()
    print("assets built ->", ASSETS)


if __name__ == "__main__":
    main()
