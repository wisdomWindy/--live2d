# -*- coding: utf-8 -*-
"""用 v2 基础立绘分层 PSD 生成 4 张表情贴图 model/textures/expr_*.png（1373x1717 RGBA）。
- blink: 闭眼弧线
- smile: 笑眼弧线 + 加强腮红
- surprised: 双眼放大 1.12
- shy: 腮红加强 + 半闭眼（眼睛纵向压缩 0.72）
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from psd_tools import PSDImage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PSD = os.path.join(ROOT, "model", "yunguo_layers.psd")
OUT = os.path.join(ROOT, "model", "textures")
W, H = 1373, 1717
EYE_C = {"eye_L": (325, 510), "eye_R": (612, 505)}
DARK = (76, 46, 30, 255)


def load_layers():
    psd = PSDImage.open(PSD)
    layers = []
    for l in psd.descendants():
        img = l.topil()
        if img is None:
            continue
        layers.append((l.name, img.convert("RGBA"), l.left, l.top))
    layers.reverse()  # PSD 自底向上
    return layers


def paste(base, img, x, y):
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tmp.paste(img, (x, y))
    base.alpha_composite(tmp)


def transform(img, sx=1.0, sy=1.0):
    if sx == 1.0 and sy == 1.0:
        return img
    w, h = img.size
    return img.resize((max(1, int(w * sx)), max(1, int(h * sy))), Image.LANCZOS)


def compose(layers, skip=(), eye_scale=None, eye_type=None, cheek_times=1):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    for name, img, x, y in layers:
        if name in skip:
            continue
        if name in EYE_C and eye_scale:
            sx, sy = eye_scale
            cx, cy = EYE_C[name]
            img = transform(img, sx, sy)
            x = int(cx - img.size[0] / 2)
            y = int(cy - img.size[1] / 2)
        paste(canvas, img, x, y)
    if cheek_times > 1:
        for name, img, x, y in layers:
            if name.startswith("cheek_"):
                a = img.split()[3].point(lambda v: min(255, int(v * 0.8)))
                img2 = img.copy()
                img2.putalpha(a)
                for _ in range(cheek_times - 1):
                    paste(canvas, img2, x, y)
    if eye_type:
        d = ImageDraw.Draw(canvas)
        for name, (cx, cy) in EYE_C.items():
            hw = 84 if name == "eye_L" else 92
            if eye_type == "calm":   # 闭眼：上拱弧线
                box = [cx - hw, cy - 30, cx + hw, cy + 60]
                d.arc(box, start=200, end=340, fill=DARK, width=11)
                for ex, ey in ((cx - hw + 6, cy - 8), (cx + hw - 6, cy - 8)):
                    d.line([(ex, ey), (ex + (-18 if ex < cx else 18), ey - 12)], fill=DARK, width=7)
            else:                    # 笑眼：下弯弧线
                box = [cx - hw, cy - 55, cx + hw, cy + 45]
                d.arc(box, start=20, end=160, fill=DARK, width=11)
    return canvas


def main():
    layers = load_layers()
    specs = {
        "expr_blink": dict(skip=("eye_L", "eye_R"), eye_type="calm"),
        "expr_smile": dict(skip=("eye_L", "eye_R"), eye_type="happy", cheek_times=2),
        "expr_surprised": dict(eye_scale=(1.12, 1.14)),
        "expr_shy": dict(eye_scale=(1.0, 0.68), cheek_times=3),
    }
    for fn, kw in specs.items():
        img = compose(layers, **kw)
        p = os.path.join(OUT, fn + ".png")
        img.save(p)
        print("saved", p, os.path.getsize(p) // 1024, "KB", img.size)


if __name__ == "__main__":
    main()