# -*- coding: utf-8 -*-
"""渲染云果模型说明视频各分镜画面（1920×1080，Pillow）。

暖奶油底色 + 橘红/青绿配色，右侧展示云果立绘、五套总览、Cubism 截图或挂件图鉴；
底部约 150px 留给合成阶段的旁白字幕条。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

_TUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TUT)
from storyboard import SCENES, VIDEO_W, VIDEO_H  # noqa: E402

SLIDE_DIR = os.path.join(_TUT, "slides")
ASSETS = os.path.join(_TUT, "assets")
ROOT = os.path.dirname(_TUT)
ITEMS_DIR = os.path.join(ROOT, "model", "vts", "items")

BASE_PNG = os.path.join(ASSETS, "yunguo_base.png")
OVERVIEW_PNG = os.path.join(ASSETS, "outfits_overview.png")
CUBISM_PNG = os.path.join(ASSETS, "cubism_saved.png")
ITEMS_GRID = os.path.join(ASSETS, "items_grid.png")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

BG_TOP = (255, 251, 244)
BG_BOT = (255, 233, 207)
CARD = (255, 255, 255)
CARD_EDGE = (247, 214, 189)
TEXT = (66, 45, 33)
SUB = (140, 106, 84)
ORANGE = (240, 122, 58)
ORANGE_DARK = (206, 86, 34)
TEAL = (47, 143, 131)
GREEN = (104, 174, 96)
CREAM = (255, 246, 233)


def font(size, bold=False, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(path, size)


def vgradient(w, h):
    img = Image.new("RGB", (w, h), BG_TOP)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = col
    return img


def add_blobs(img):
    """加几个低透明度装饰圆，避免背景单调。"""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.ellipse((1380, -180, 2140, 580), fill=(255, 196, 130, 70))
    d.ellipse((-220, 720, 460, 1400), fill=(120, 198, 182, 60))
    d.ellipse((1100, 620, 1500, 1020), fill=(255, 170, 110, 45))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    return img.convert("RGB")


def wrap_text(draw, text, fnt, max_w):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if not cur:
            cur = ch
            continue
        if draw.textbbox((0, 0), cur + ch, font=fnt)[2] > max_w:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def rounded_card(img, box, radius=28, fill=CARD, outline=CARD_EDGE, width=2, shadow=True):
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((box[0] + 6, box[1] + 10, box[2] + 6, box[3] + 10), radius, fill=(150, 90, 40, 45))
        sh = sh.filter(ImageFilter.GaussianBlur(12))
        img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=radius, fill=fill + (255,), outline=outline + (255,), width=width)


def paste_rgba(img, src, box):
    """把 RGBA 图缩放到 box 内并居中贴入。"""
    x0, y0, x1, y1 = box
    w, h = src.size
    scale = min((x1 - x0) / w, (y1 - y0) / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    r = src.resize((nw, nh), Image.LANCZOS)
    px = x0 + (x1 - x0 - nw) // 2
    py = y0 + (y1 - y0 - nh) // 2
    img.alpha_composite(r, (px, py))


def make_items_grid():
    """把 17 张挂件图排成 5 列图鉴。"""
    items = sorted(f for f in os.listdir(ITEMS_DIR) if f.lower().endswith(".png"))
    cols = 5
    rows = (len(items) + cols - 1) // cols
    cell_w, cell_h = 168, 172
    sheet = Image.new("RGBA", (cols * cell_w + 16, rows * cell_h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(sheet)
    f = font(17, bold=True)
    for i, fn in enumerate(items):
        cx = 8 + (i % cols) * cell_w
        cy = 8 + (i // cols) * cell_h
        d.rounded_rectangle((cx + 4, cy + 4, cx + cell_w - 6, cy + cell_h - 6), 18,
                            fill=(255, 250, 242, 255), outline=(235, 205, 180, 255), width=2)
        im = Image.open(os.path.join(ITEMS_DIR, fn)).convert("RGBA")
        # 挂件图保留整张画布，先按 alpha 裁掉透明留白再展示
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        paste_rgba(sheet, im, (cx + 16, cy + 10, cx + cell_w - 18, cy + cell_h - 36))
        label = os.path.splitext(fn)[0]
        bb = d.textbbox((0, 0), label, font=f)
        d.text((cx + (cell_w - (bb[2] - bb[0])) / 2, cy + cell_h - 32), label, font=f, fill=TEXT + (255,))
    sheet.save(ITEMS_GRID, "PNG")


def draw_character(img, box, shadow=True):
    if shadow:
        d = ImageDraw.Draw(img)
        cx = (box[0] + box[2]) // 2
        d.ellipse((cx - 190, box[3] - 52, cx + 190, box[3] + 10), fill=(206, 150, 108, 80))
    ch = Image.open(BASE_PNG).convert("RGBA")
    paste_rgba(img, ch, box)


def draw_visual(img, sc):
    v = sc.get("visual", "character")
    d = ImageDraw.Draw(img)
    if v == "character":
        # 装饰圆
        d.ellipse((1130, 120, 1730, 720), fill=(255, 224, 192, 180))
        d.ellipse((1210, 200, 1650, 640), fill=(255, 246, 232, 220))
        draw_character(img, (1060, 95, 1820, 860))
    elif v == "overview":
        rounded_card(img, (990, 150, 1860, 412), radius=24)
        ov = Image.open(OVERVIEW_PNG).convert("RGBA")
        paste_rgba(img, ov, (1006, 166, 1844, 396))
        # 部件数徽章
        chips = [("基础 · 21 层", ORANGE), ("01 竹露园丁 · 24 层", TEAL), ("02 苹果祭 · 26 层", ORANGE_DARK),
                 ("03 炉边暖冬 · 27 层", GREEN), ("04 星露夜话 · 27 层", TEAL)]
        f = font(24, bold=True)
        x, y = 1000, 448
        for label, col in chips:
            tw = d.textbbox((0, 0), label, font=f)[2]
            w = tw + 38
            if x + w > 1870:
                x = 1000
                y += 60
            d.rounded_rectangle((x, y, x + w, y + 50), 25, fill=col)
            d.text((x + 19, y + 9), label, font=f, fill=(255, 255, 255))
            x += w + 12
        # 下方展示基础立绘（避开徽章区域）
        d.ellipse((1310, 600, 1650, 905), fill=(255, 224, 192, 170))
        draw_character(img, (1300, 600, 1660, 888))
    elif v == "cubism":
        rounded_card(img, (985, 128, 1865, 640), radius=24)
        shot = Image.open(CUBISM_PNG).convert("RGBA")
        # 取中间编辑器区域
        w, h = shot.size
        crop = shot.crop((0, 0, w, h))
        paste_rgba(img, crop, (997, 140, 1853, 628))
        files = ["yunguo.moc3  (SDK 4.2 / MOC3 v4)", "yunguo.2048/texture_00.png  (2048 图集)",
                 "yunguo.cdi3.json  (27 参数)", "yunguo.model3.json  (VTS 入口)"]
        f = font(25, bold=True)
        y = 668
        for t in files:
            d.rounded_rectangle((1000, y, 1845, y + 48), 16, fill=(255, 250, 242), outline=CARD_EDGE, width=2)
            d.ellipse((1020, y + 16, 1036, y + 32), fill=ORANGE)
            d.text((1052, y + 7), t, font=f, fill=TEXT)
            y += 56
    elif v == "items":
        rounded_card(img, (985, 130, 1865, 880), radius=24)
        grid = Image.open(ITEMS_GRID).convert("RGBA")
        paste_rgba(img, grid, (1000, 145, 1850, 865))
    elif v == "expressions":
        d.ellipse((1090, 130, 1650, 690), fill=(255, 224, 192, 170))
        draw_character(img, (1090, 105, 1640, 790))
        # 右侧标签列
        tags = [("表情", ORANGE), ("normal 正常", TEAL), ("blink 眨眼", TEAL), ("smile 微笑", TEAL),
                ("surprised 惊讶", TEAL), ("shy 害羞", TEAL), ("动作", ORANGE_DARK),
                ("Idle 待机呼吸", GREEN), ("TapBody 点头", GREEN), ("ShakeHead 摇头", GREEN)]
        f = font(24, bold=True)
        y = 150
        for label, col in tags:
            tw = d.textbbox((0, 0), label, font=f)[2]
            w = max(196, tw + 40)
            d.rounded_rectangle((1640, y, 1640 + w, y + 46), 23, fill=col)
            d.text((1640 + 20, y + 7), label, font=f, fill=(255, 255, 255))
            y += 56
    elif v == "end":
        d.ellipse((1120, 120, 1700, 700), fill=(255, 224, 192, 180))
        draw_character(img, (1080, 86, 1760, 752))
        rounded_card(img, (1000, 768, 1860, 880), radius=20, fill=(255, 250, 242))
        f1 = font(24, bold=True)
        f2 = font(21)
        d.text((1024, 780), "入口文件", font=f1, fill=ORANGE_DARK)
        d.text((1024, 813), "model/vts/yunguo/yunguo.model3.json", font=f2, fill=TEXT)
        d.text((1024, 842), "说明文档  docs/VTS_使用说明.md", font=f2, fill=TEXT)


def render_scene(sc, idx, total):
    img = vgradient(VIDEO_W, VIDEO_H)
    img = add_blobs(img).convert("RGBA")

    # 右上角页脚
    d = ImageDraw.Draw(img)
    f_foot = font(20)
    foot = f"云果 Live2D 模型说明 · {idx + 1:02d}/{total:02d}"
    tw = d.textbbox((0, 0), foot, font=f_foot)[2]
    d.text((VIDEO_W - 70 - tw, 38), foot, font=f_foot, fill=SUB)

    # 左侧内容区
    left = 86
    max_w = 850
    # 徽章
    f_badge = font(26, bold=True)
    bw = d.textbbox((0, 0), sc["badge"], font=f_badge)[2] + 44
    d.rounded_rectangle((left, 78, left + bw, 130), 26, fill=ORANGE)
    d.text((left + 22, 86), sc["badge"], font=f_badge, fill=(255, 255, 255))

    # 标题
    title_f = font(62) if len(sc["title"]) <= 11 else font(54)
    title_lines = wrap_text(d, sc["title"], title_f, max_w)
    y = 150
    for ln in title_lines:
        d.text((left, y), ln, font=title_f, fill=TEXT)
        y += 76

    # 副标题
    sub_f = font(28)
    for ln in wrap_text(d, sc["subtitle"], sub_f, max_w):
        d.text((left, y), ln, font=sub_f, fill=SUB)
        y += 40
    y += 18

    # 要点卡片
    f_b = font(30)
    line_h = 43
    pad_x, pad_y = 26, 20
    for i, b in enumerate(sc["bullets"]):
        lines = wrap_text(d, b, f_b, max_w - pad_x * 2 - 30)
        card_h = pad_y * 2 + len(lines) * line_h - 6
        rounded_card(img, (left, y, left + max_w, y + card_h), radius=22, shadow=True)
        d = ImageDraw.Draw(img)
        col = ORANGE if i % 2 == 0 else TEAL
        d.ellipse((left + pad_x, y + pad_y + 10, left + pad_x + 14, y + pad_y + 24), fill=col)
        ty = y + pad_y - 2
        for ln in lines:
            d.text((left + pad_x + 28, ty), ln, font=f_b, fill=TEXT)
            ty += line_h
        y += card_h + 16
        if y > 865:
            break

    draw_visual(img, sc)

    out = os.path.join(SLIDE_DIR, f"{sc['id']}.png")
    img.convert("RGB").save(out, "PNG")
    return out


def main():
    os.makedirs(SLIDE_DIR, exist_ok=True)
    make_items_grid()
    total = len(SCENES)
    for i, sc in enumerate(SCENES):
        out = render_scene(sc, i, total)
        print("slide ->", out)


if __name__ == "__main__":
    main()