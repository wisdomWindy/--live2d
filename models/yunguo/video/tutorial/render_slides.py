# -*- coding: utf-8 -*-
"""Render 1920x1080 slides for the Yun Guo Live2D usage tutorial."""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from storyboard import SCENES, VIDEO_W, VIDEO_H  # noqa: E402

SLIDE_DIR = os.path.join(HERE, "slides")
ASSETS = os.path.join(HERE, "assets")

BASE_PNG = os.path.join(ASSETS, "yunguo_base.png")
OVERVIEW_PNG = os.path.join(ASSETS, "outfits_overview.png")
EXPR_GRID = os.path.join(ASSETS, "expression_grid.png")
ITEMS_GRID = os.path.join(ASSETS, "items_grid.png")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

BG_TOP = (255, 251, 244)
BG_BOT = (255, 232, 204)
CARD = (255, 255, 255)
CARD_EDGE = (244, 211, 184)
TEXT = (64, 44, 32)
SUB = (140, 106, 84)
ORANGE = (238, 119, 55)
ORANGE_DARK = (203, 84, 34)
TEAL = (43, 143, 130)
GREEN = (100, 170, 94)
CREAM = (255, 247, 236)
PINK_BG = (255, 219, 226)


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
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.ellipse((1360, -200, 2180, 620), fill=(255, 193, 126, 70))
    d.ellipse((-260, 700, 480, 1440), fill=(112, 196, 180, 62))
    d.ellipse((1080, 580, 1520, 1020), fill=(255, 168, 108, 42))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    return img.convert("RGB")


def _tokens(text):
    """Keep ASCII words/paths together, keep CJK chars separate, attach punctuation."""
    raw = re.findall(r"[A-Za-z0-9_./\\:*+\-]+|\n|[^\n]", text)
    out, pending = [], ""
    NO_START = "，。；：、！？）》」』”’…,.;:!?)\u3001"
    for t in raw:
        if t == "\n":
            if pending:
                out.append(pending)
                pending = ""
            out.append("\n")
        elif len(t) == 1 and t in NO_START:
            pending += t
        elif t in (" ",):
            if pending:
                out.append(pending)
                pending = ""
            out.append(" ")
        else:
            if pending:
                out.append(pending)
                pending = ""
            out.append(t)
    if pending:
        out.append(pending)
    return out


def wrap_text(draw, text, fnt, max_w):
    lines, cur = [], ""
    for tok in _tokens(text):
        if tok == "\n":
            lines.append(cur)
            cur = ""
            continue
        if not cur:
            cur = tok
            continue
        if draw.textbbox((0, 0), cur + tok, font=fnt)[2] > max_w:
            if tok == " ":
                lines.append(cur)
                cur = ""
            else:
                lines.append(cur.rstrip())
                cur = tok
        else:
            cur += tok
    if cur:
        lines.append(cur.rstrip())
    return lines


def rounded_card(img, box, radius=26, fill=CARD, outline=CARD_EDGE, width=2, shadow=True):
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((box[0] + 5, box[1] + 9, box[2] + 5, box[3] + 9), radius,
                             fill=(150, 90, 40, 42))
        sh = sh.filter(ImageFilter.GaussianBlur(11))
        img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=radius, fill=fill + (255,), outline=outline + (255,), width=width)


def paste_rgba(img, src, box, align="center"):
    x0, y0, x1, y1 = box
    w, h = src.size
    scale = min((x1 - x0) / w, (y1 - y0) / h)
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    r = src.resize((nw, nh), Image.LANCZOS)
    px = x0 + (x1 - x0 - nw) // 2
    py = y0 + (y1 - y0 - nh) // 2 if align == "center" else y0
    img.alpha_composite(r, (px, py))
    return px, py, nw, nh


def draw_character(img, box):
    d = ImageDraw.Draw(img)
    cx = (box[0] + box[2]) // 2
    d.ellipse((cx - 235, box[3] - 62, cx + 235, box[3] + 12), fill=(196, 136, 92, 75))
    ch = Image.open(BASE_PNG).convert("RGBA")
    paste_rgba(img, ch, box)


def bullet_cards(img, sc, left=78, max_w=875, y_start=300, f_size=27, line_h=38):
    d = ImageDraw.Draw(img)
    f_b = font(f_size)
    pad_x, pad_y, gap = 24, 15, 12
    y = y_start
    for i, b in enumerate(sc["bullets"]):
        lines = wrap_text(d, b, f_b, max_w - pad_x * 2 - 28)
        card_h = pad_y * 2 + len(lines) * line_h - 5
        if y + card_h > 915:
            # tighten spacing for dense slides
            gap = 8
        rounded_card(img, (left, y, left + max_w, y + card_h), radius=19, shadow=True)
        d = ImageDraw.Draw(img)
        col = ORANGE if i % 2 == 0 else TEAL
        d.ellipse((left + pad_x, y + pad_y + 10, left + pad_x + 13, y + pad_y + 23), fill=col)
        ty = y + pad_y - 3
        for ln in lines:
            d.text((left + pad_x + 27, ty), ln, font=f_b, fill=TEXT)
            ty += line_h
        y += card_h + gap
    return d


def draw_package_visual(img):
    rounded_card(img, (982, 126, 1858, 900), radius=24)
    d = ImageDraw.Draw(img)
    # window dots
    for i, c in enumerate([(255, 114, 94), (255, 196, 84), (110, 200, 120)]):
        d.ellipse((1002 + i * 26, 146, 1018 + i * 26, 162), fill=c)
    d.text((1092, 140), "model / vts  ·  目录结构", font=font(22, True), fill=SUB)
    d.line((1002, 178, 1838, 178), fill=(238, 219, 202), width=2)

    lines = [
        ("model/vts/", TEXT, True),
        ("├─ yunguo/", ORANGE_DARK, True),
        ("│  ├─ yunguo.moc3", TEXT, False),
        ("│  ├─ yunguo.4096/texture_00.png", TEXT, False),
        ("│  ├─ yunguo.model3.json          ← VTS 入口", ORANGE_DARK, True),
        ("│  ├─ yunguo.cdi3.json / physics3.json", TEXT, False),
        ("│  ├─ yunguo.vtube.json           参数映射预设", TEXT, False),
        ("│  ├─ expressions/   13 个 .exp3.json", TEXT, False),
        ("│  ├─ motions/       11 段 .motion3.json", TEXT, False),
        ("│  └─ animations/    idle.motion3.json", TEXT, False),
        ("├─ yunguo_01/   竹露园丁", TEAL, True),
        ("├─ yunguo_02/   苹果祭", TEAL, True),
        ("├─ yunguo_03/   炉边暖冬", TEAL, True),
        ("├─ yunguo_04/   星露夜话", TEAL, True),
        ("└─ items/       17 张透明 PNG 挂件", GREEN, True),
    ]
    y = 196
    for text, col, bold in lines:
        if "← VTS 入口" in text:
            d.rounded_rectangle((1000, y - 5, 1838, y + 32), 10, fill=(255, 238, 220))
        d.text((1008, y), text, font=font(21, bold=bold), fill=col)
        y += 42
    d.text((1004, 846), "五个模型文件夹 + items，整体复制，内部结构不要打乱",
           font=font(21, True), fill=SUB)


def draw_install_visual(img):
    # VTS-like mock window
    rounded_card(img, (980, 118, 1868, 600), radius=22)
    d = ImageDraw.Draw(img)
    win_w, win_h = 848, 442
    win = Image.new("RGB", (win_w, win_h), PINK_BG)
    wd = ImageDraw.Draw(win)
    for k in range(-win_h, win_w + 60, 46):
        wd.line((k, win_h, k + win_h, 0), fill=(255, 233, 238), width=12)
    img.paste(win, (1000, 138))
    d = ImageDraw.Draw(img)
    d.rectangle((1000, 138, 1848, 176), fill=(255, 255, 255))
    d.text((1018, 146), "VTube Studio", font=font(20, True), fill=(90, 70, 70))
    # left icon column
    for i, col in enumerate([(255, 150, 170), (255, 205, 120), (170, 218, 150), (150, 200, 255), (220, 170, 255)]):
        d.ellipse((1018, 200 + i * 66, 1062, 244 + i * 66), fill=col)
    # model list panel
    rounded_card(img, (1130, 196, 1830, 574), radius=18, fill=(255, 255, 255), shadow=False)
    d = ImageDraw.Draw(img)
    d.text((1156, 210), "模型 / Models", font=font(24, True), fill=TEXT)
    rows = ["基础版 云果  (yunguo)", "01 竹露园丁  (yunguo_01)", "02 苹果祭  (yunguo_02)",
            "03 炉边暖冬  (yunguo_03)", "04 星露夜话  (yunguo_04)"]
    for i, r in enumerate(rows):
        ry = 260 + i * 58
        if i == 0:
            d.rounded_rectangle((1148, ry - 6, 1812, ry + 44), 14, fill=(255, 235, 218),
                                outline=ORANGE, width=2)
            d.ellipse((1162, ry + 8, 1184, ry + 30), fill=ORANGE)
            d.text((1200, ry + 2), r + "  · 已载入", font=font(24, True), fill=ORANGE_DARK)
        else:
            d.ellipse((1162, ry + 8, 1184, ry + 30), fill=(206, 228, 220))
            d.text((1200, ry + 2), r, font=font(23), fill=TEXT)
    d.text((1152, 550), "界面示意：模型面板 → 点选 model3.json 载入", font=font(19), fill=SUB)

    # path cards below
    rounded_card(img, (980, 630, 1868, 900), radius=22)
    d = ImageDraw.Draw(img)
    d.text((1008, 646), "把整个文件夹复制到 Live2DModels：", font=font(25, True), fill=TEXT)
    d.text((1008, 692), "Steam 安装目录", font=font(20, True), fill=ORANGE_DARK)
    d.text((1008, 722), "…\\VTube Studio\\VTube Studio_Data\\StreamingAssets\\Live2DModels\\",
           font=font(19), fill=TEXT)
    d.text((1008, 766), "或文档目录", font=font(20, True), fill=TEAL)
    d.text((1008, 796), "…\\Documents\\VTube Studio\\Live2DModels\\", font=font(19), fill=TEXT)
    d.text((1008, 848), "包含：yunguo、yunguo_01、yunguo_02、yunguo_03、yunguo_04",
           font=font(20, True), fill=SUB)


def draw_tracking_visual(img):
    d = ImageDraw.Draw(img)
    d.ellipse((1120, 110, 1740, 730), fill=(255, 224, 192, 180))
    d.ellipse((1175, 165, 1685, 675), fill=(255, 246, 232, 220))
    draw_character(img, (1120, 64, 1750, 826))
    d = ImageDraw.Draw(img)
    chips = [
        ((982, 142, 1210, 202), "转头 / 歪头", ORANGE),
        ((1630, 176, 1862, 236), "眨眼", TEAL),
        ((966, 386, 1196, 446), "眼珠跟随", ORANGE_DARK),
        ((1650, 430, 1872, 490), "嘴巴开合", GREEN),
        ((994, 660, 1218, 720), "眉毛表情", TEAL),
        ((1630, 674, 1872, 734), "物理摆动", ORANGE),
    ]
    f = font(23, True)
    for box, label, col in chips:
        rounded_card(img, box, radius=25, fill=(255, 255, 255), outline=col, width=3, shadow=True)
        d = ImageDraw.Draw(img)
        bb = d.textbbox((0, 0), label, font=f)
        d.text((box[0] + (box[2] - box[0] - (bb[2] - bb[0])) / 2, box[1] + 12),
               label, font=f, fill=col)
    # bottom hint strip
    rounded_card(img, (1020, 828, 1840, 898), radius=22, fill=(255, 250, 242))
    d = ImageDraw.Draw(img)
    d.text((1048, 844), "第一次先做一次中性表情校准：脸正对镜头，自然睁眼闭嘴",
           font=font(21, True), fill=SUB)


def draw_expressions_visual(img):
    grid = Image.open(EXPR_GRID).convert("RGBA")
    paste_rgba(img, grid, (975, 120, 1865, 490))
    d = ImageDraw.Draw(img)
    rounded_card(img, (982, 506, 1860, 900), radius=22)
    d = ImageDraw.Draw(img)
    d.text((1008, 520), "动作 / Animations（11 段）", font=font(24, True), fill=TEXT)
    motions = ["Idle 待机", "TapBody 点头", "ShakeHead 摇头", "Wave 挥手", "Nod 点头",
               "AngryShake 生气", "Dance 跳舞", "Yawn 哈欠", "LookAround 张望",
               "Excited 兴奋", "Greet 打招呼"]
    f = font(21, True)
    x, y = 1002, 566
    for i, m in enumerate(motions):
        tw = d.textbbox((0, 0), m, font=f)[2]
        w = tw + 34
        if x + w > 1845:
            x = 1002
            y += 48
        col = ORANGE if i in (0, 3, 10) else TEAL
        d.rounded_rectangle((x, y, x + w, y + 38), 19, fill=col)
        d.text((x + 17, y + 5), m, font=f, fill=(255, 255, 255))
        x += w + 10
    d.text((1008, 842), "热键绑定：设置 → 热键（表情 / 动画 / 加载模型）",
           font=font(21, True), fill=ORANGE_DARK)


def draw_outfits_items_visual(img):
    ov = Image.open(OVERVIEW_PNG).convert("RGBA")
    paste_rgba(img, ov, (978, 118, 1862, 380))
    it = Image.open(ITEMS_GRID).convert("RGBA")
    paste_rgba(img, it, (978, 396, 1862, 890))
    d = ImageDraw.Draw(img)
    rounded_card(img, (1010, 402, 1832, 448), radius=22, fill=(255, 250, 242), shadow=False)
    d = ImageDraw.Draw(img)
    d.text((1034, 409), "items/ 挂件 17 件 · VTS 物品面板加载为自定义 Item",
           font=font(21, True), fill=SUB)


def draw_workflow(img, sc):
    d = ImageDraw.Draw(img)
    xs = [72, 668, 1264]
    ys = [246, 560]
    w, h = 566, 276
    for i, (num, title, desc) in enumerate(sc["steps"]):
        x = xs[i % 3]
        y = ys[i // 3]
        col = ORANGE if i % 2 == 0 else TEAL
        rounded_card(img, (x, y, x + w, y + h), radius=24)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x + 24, y + 22, x + 94, y + 84), 18, fill=col)
        fnum = font(34, True)
        nb = d.textbbox((0, 0), num, font=fnum)
        d.text((x + 59 - (nb[2] - nb[0]) / 2, y + 29), num, font=fnum, fill=(255, 255, 255))
        d.text((x + 112, y + 32), title, font=font(34, True), fill=TEXT)
        lines = wrap_text(d, desc, font(24), w - 56)
        ty = y + 108
        for ln in lines[:4]:
            d.text((x + 28, ty), ln, font=font(24), fill=SUB if i < 5 else TEXT)
            ty += 38
        if i < 5:
            # small arrow between horizontal steps
            if i % 3 < 2:
                ax = x + w + 4
                ay = y + h // 2
                d.polygon([(ax, ay - 12), (ax + 22, ay), (ax, ay + 12)], fill=(238, 190, 150))
    # bottom note
    rounded_card(img, (72, 854, 1830, 914), radius=22, fill=(255, 249, 240))
    d = ImageDraw.Draw(img)
    d.text((100, 866), "直播 / 录屏：VTS 虚拟摄像头 或 Spout2 / 窗口采集 → OBS；透明背景请在 VTS 关闭背景后再输出",
           font=font(22, True), fill=SUB)


def draw_faq(img, sc):
    d = ImageDraw.Draw(img)
    xs = [70, 975]
    ys = [242, 462, 682]
    w, h = 875, 200
    for i, (q, a) in enumerate(sc["faq"]):
        x = xs[i % 2]
        y = ys[i // 2]
        col = ORANGE if i % 2 == 0 else TEAL
        rounded_card(img, (x, y, x + w, y + h), radius=22)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x + 22, y + 20, x + 70, y + 68), 15, fill=col)
        fq = font(28, True)
        qb = d.textbbox((0, 0), f"{i + 1}", font=fq)
        d.text((x + 46 - (qb[2] - qb[0]) / 2, y + 25), f"{i + 1}", font=fq, fill=(255, 255, 255))
        d.text((x + 86, y + 22), q, font=font(28, True), fill=TEXT)
        lines = wrap_text(d, a, font(22), w - 112)
        ty = y + 84
        for ln in lines[:3]:
            d.text((x + 86, ty), ln, font=font(22), fill=SUB)
            ty += 34


def draw_visual(img, sc):
    v = sc.get("visual", "character")
    if v == "character":
        d = ImageDraw.Draw(img)
        d.ellipse((1090, 110, 1730, 750), fill=(255, 222, 190, 180))
        d.ellipse((1155, 175, 1665, 685), fill=(255, 246, 232, 220))
        draw_character(img, (1070, 70, 1810, 925))
    elif v == "package":
        draw_package_visual(img)
    elif v == "install":
        draw_install_visual(img)
    elif v == "tracking":
        draw_tracking_visual(img)
    elif v == "expressions":
        draw_expressions_visual(img)
    elif v == "outfits_items":
        draw_outfits_items_visual(img)
    elif v == "end":
        d = ImageDraw.Draw(img)
        d.ellipse((1110, 110, 1710, 710), fill=(255, 222, 190, 180))
        d.ellipse((1165, 165, 1655, 655), fill=(255, 246, 232, 220))
        draw_character(img, (1110, 44, 1760, 760))
        rounded_card(img, (1000, 780, 1860, 900), radius=20, fill=(255, 250, 242))
        d = ImageDraw.Draw(img)
        d.text((1024, 792), "入口文件", font=font(23, True), fill=ORANGE_DARK)
        d.text((1024, 824), "model/vts/yunguo/yunguo.model3.json", font=font(21, mono=False), fill=TEXT)
        d.text((1024, 856), "图文说明  docs/云果Live2D使用教程.md", font=font(21), fill=TEXT)


def render_scene(sc, idx, total):
    img = add_blobs(vgradient(VIDEO_W, VIDEO_H)).convert("RGBA")
    d = ImageDraw.Draw(img)

    # header: badge + title + subtitle
    left = 78
    f_badge = font(25, True)
    bw = d.textbbox((0, 0), sc["badge"], font=f_badge)[2] + 42
    d.rounded_rectangle((left, 54, left + bw, 104), 25, fill=ORANGE)
    d.text((left + 21, 62), sc["badge"], font=f_badge, fill=(255, 255, 255))

    title_f = font(58) if len(sc["title"]) <= 13 else font(50)
    if sc["kind"] in ("workflow", "faq"):
        d.text((left, 122), sc["title"], font=title_f, fill=TEXT)
        d.text((left, 194), sc["subtitle"], font=font(26), fill=SUB)
        if sc["kind"] == "workflow":
            draw_workflow(img, sc)
        else:
            draw_faq(img, sc)
    else:
        d.text((left, 122), sc["title"], font=title_f, fill=TEXT)
        d.text((left, 192), sc["subtitle"], font=font(25), fill=SUB)
        if sc["visual"] == "character" and sc["kind"] == "opener":
            # slightly larger opening bullets
            bullet_cards(img, sc, y_start=292, f_size=28, line_h=40)
        elif sc["visual"] == "end":
            bullet_cards(img, sc, y_start=270, f_size=25, line_h=36)
        else:
            y0 = 300
            if sc["id"] == "03_install":
                y0 = 262
            elif sc["id"] == "04_tracking":
                y0 = 266
            bullet_cards(img, sc, y_start=y0, f_size=26, line_h=36)
        draw_visual(img, sc)

    # footer
    d = ImageDraw.Draw(img)
    f_foot = font(19)
    foot = f"云果 Live2D 使用教程 · {idx + 1:02d}/{total:02d}"
    tw = d.textbbox((0, 0), foot, font=f_foot)[2]
    d.text((VIDEO_W - 64 - tw, 32), foot, font=f_foot, fill=SUB)
    # thin progress bar at top
    d.rectangle((0, 0, VIDEO_W, 8), fill=(252, 224, 200))
    d.rectangle((0, 0, int(VIDEO_W * (idx + 0.2) / total), 8), fill=ORANGE)

    out = os.path.join(SLIDE_DIR, f"{sc['id']}.png")
    img.convert("RGB").save(out, "PNG")
    return out


def main():
    os.makedirs(SLIDE_DIR, exist_ok=True)
    total = len(SCENES)
    for i, sc in enumerate(SCENES):
        out = render_scene(sc, i, total)
        print("slide ->", out)


if __name__ == "__main__":
    main()
