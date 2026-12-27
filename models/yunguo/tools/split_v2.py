# -*- coding: utf-8 -*-
"""
v2 官方毛绒狐形象：基础立绘 + 4 套换装 → Live2D 分层 PSD
输入：docs/redesign/云果_官方风基础立绘_v2.png、docs/outfits/0X_*.png（1373x1717 RGBA）
输出：model/yunguo_layers.psd (+ model/parts/*.png)
      model/outfits/outfit0X/yunguo_0X_layers.psd (+ parts/*.png)
      tools/v2_work/0X_sheet.png 自检拼版
用法：python tools/split_v2.py [base|01|02|03|04|all]
切分沿用旧版思路：由后到前给每层一个“领地”（多边形/椭圆并集，可排除），
前景层先认领不透明像素；没被任何领地覆盖的散像素按最近领地归属，保证拼回逐像素一致。
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tools", "v2_work")

SRC = {
    "base": os.path.join(ROOT, "docs", "redesign", "云果_官方风基础立绘_v2.png"),
    "01": os.path.join(ROOT, "docs", "outfits", "01_竹露园丁.png"),
    "02": os.path.join(ROOT, "docs", "outfits", "02_苹果祭.png"),
    "03": os.path.join(ROOT, "docs", "outfits", "03_炉边暖冬.png"),
    "04": os.path.join(ROOT, "docs", "outfits", "04_星露夜话.png"),
}
OUT_DIR = {
    "base": (os.path.join(ROOT, "model"), "yunguo_layers.psd", "parts"),
    "01": (os.path.join(ROOT, "model", "outfits", "outfit01"), "yunguo_01_layers.psd", "parts"),
    "02": (os.path.join(ROOT, "model", "outfits", "outfit02"), "yunguo_02_layers.psd", "parts"),
    "03": (os.path.join(ROOT, "model", "outfits", "outfit03"), "yunguo_03_layers.psd", "parts"),
    "04": (os.path.join(ROOT, "model", "outfits", "outfit04"), "yunguo_04_layers.psd", "parts"),
}


def P(*pts):
    return ("p", list(pts))


def E(cx, cy, rx, ry):
    return ("e", cx, cy, rx, ry)


def R(x0, y0, x1, y1):
    return ("r", x0, y0, x1, y1)


# ---------------- 通用部件 ----------------
TAIL = P((820, 780), (900, 700), (1080, 680), (1330, 730), (1350, 1000), (1330, 1150),
         (1200, 1290), (960, 1340), (760, 1330), (660, 1250), (690, 1100), (740, 960))
LEG_L = P((250, 1235), (472, 1235), (500, 1440), (515, 1700), (255, 1700))
LEG_R = P((470, 1240), (765, 1240), (765, 1700), (500, 1700), (488, 1440))
ARM_L = P((310, 760), (250, 840), (180, 920), (95, 985), (40, 1020), (30, 1110), (85, 1155),
          (185, 1145), (235, 1085), (265, 1010), (330, 985), (395, 935), (405, 880),
          (385, 810), (345, 765))
ARM_R = P((600, 770), (680, 820), (770, 890), (860, 950), (930, 1020), (965, 1090),
          (945, 1140), (875, 1150), (812, 1122), (785, 1070), (762, 1008), (712, 962),
          (662, 912), (618, 852), (590, 800))
FACE = P((190, 330), (800, 330), (830, 520), (790, 640), (700, 700), (620, 715),
         (560, 770), (380, 770), (330, 715), (240, 690), (165, 600), (150, 480))
EAR_L = P((185, 300), (180, 200), (190, 110), (235, 50), (300, 35), (400, 65), (450, 115),
          (440, 200), (420, 290), (380, 330), (300, 355), (230, 345))
EAR_R = P((660, 170), (690, 70), (800, 35), (900, 95), (912, 180), (905, 290), (870, 350),
          (800, 365), (720, 330), (675, 260))
BUN = [P((335, 250), (360, 180), (420, 150), (520, 150), (580, 190), (595, 260), (570, 325),
         (500, 345), (420, 345), (360, 310)),
       P((430, 40), (560, 40), (575, 95), (650, 95), (655, 160), (600, 160), (600, 200),
         (430, 200), (420, 100))]
BRAID_L = P((250, 690), (330, 675), (400, 700), (405, 770), (340, 795), (270, 780), (240, 730))
BRAID_R = P((760, 690), (830, 675), (880, 720), (895, 790), (840, 810), (780, 780), (755, 730))


def head_layers():
    """由后到前：发髻、双耳、脸基底、双辫、眉、眼、鼻、嘴（腮红为叠加层另行处理）"""
    return [
        ("hair_bun", BUN),
        ("ear_L", [EAR_L]),
        ("ear_R", [EAR_R]),
        ("face_head", [FACE]),
        ("braid_L", [BRAID_L]),
        ("braid_R", [BRAID_R]),
        ("brow_L", [E(310, 448, 62, 44)]),
        ("brow_R", [E(615, 438, 86, 46)]),
        ("eye_L", [E(325, 510, 98, 98)]),
        ("eye_R", [E(612, 505, 100, 100)]),
        ("nose", [E(442, 567, 28, 20)]),
        ("mouth", [E(462, 625, 72, 42)]),
    ]


CHEEKS = {"cheek_L": (352, 626, 52, 14), "cheek_R": (598, 620, 52, 14)}
CHEEKS_04 = {"cheek_L": (400, 592, 40, 14), "cheek_R": (672, 588, 50, 14)}


def def_base():
    L = [
        ("tail", [TAIL]),
        ("leg_L", [LEG_L]),
        ("leg_R", [LEG_R]),
        ("overalls", [P((305, 725), (650, 725), (655, 900), (668, 1010), (765, 1140), (760, 1255),
                        (560, 1290), (360, 1290), (240, 1262), (252, 1140), (300, 1000),
                        (305, 880))]),
        ("arm_L", [ARM_L]),
        ("arm_R", [ARM_R]),
        ("gourd", [P((520, 965), (610, 935), (655, 955), (680, 1040), (665, 1125), (610, 1155),
                     (550, 1135), (520, 1080), (530, 1000))]),
    ]
    return L + head_layers()


def def_01():
    L = [
        ("tail", [TAIL]),
        ("hat_straw", [P((690, 680), (760, 635), (900, 640), (1000, 700), (1050, 800),
                         (1060, 900), (1020, 1000), (960, 1060), (880, 1080), (800, 1020),
                         (730, 920), (690, 820))]),
        ("leg_L", [LEG_L]),
        ("leg_R", [LEG_R]),
        ("overalls", [P((290, 770), (650, 760), (650, 900), (690, 1040), (760, 1150), (755, 1330),
                        (420, 1335), (230, 1310), (240, 1200), (280, 1000), (290, 900))]),
        ("arm_L", [ARM_L]),
        ("arm_R", [ARM_R]),
        ("cape", [P((230, 860), (270, 800), (340, 760), (400, 725), (470, 725), (540, 740),
                    (610, 715), (700, 735), (790, 800), (835, 860), (800, 905), (700, 905),
                    (620, 885), (560, 865), (470, 905), (380, 925), (290, 925), (235, 905))]),
        ("toolbag", [P((400, 860), (450, 850), (620, 1020), (690, 955), (705, 1020), (705, 1170),
                       (665, 1225), (560, 1230), (520, 1180), (510, 1090), (500, 1050), (420, 910))]),
    ]
    H = head_layers()
    out = L + H[:1] + [("leaf_clip", [P((660, 360), (700, 330), (760, 340), (775, 380),
                                         (740, 440), (700, 455), (670, 420))])] + H[1:]
    return out


def def_02():
    L = [
        ("tail", [TAIL]),
        ("leg_L", [LEG_L]),
        ("leg_R", [LEG_R]),
        ("dress", [P((330, 700), (620, 700), (700, 820), (760, 1000), (745, 1130), (700, 1250),
                     (660, 1295), (280, 1295), (230, 1250), (240, 1120), (280, 980), (320, 860))]),
        ("haori", [P((300, 690), (640, 690), (760, 760), (900, 830), (905, 1310), (900, 1440),
                     (800, 1440), (760, 1330), (735, 1210), (700, 1060), (640, 1000), (560, 930),
                     (420, 930), (360, 1000), (330, 1130), (250, 1300), (220, 1430), (110, 1440),
                     (100, 1310), (90, 1150), (110, 960), (180, 860), (240, 760)),
                    ("ex", [(320, 700), (640, 705), (720, 860), (760, 1050), (740, 1295),
                            (240, 1295), (260, 1080), (300, 880)])]),
        ("obi", [P((340, 870), (640, 860), (650, 985), (600, 1010), (540, 990), (470, 1000),
                   (400, 1010), (340, 990))]),
        ("bell_cord", [P((380, 980), (520, 975), (565, 1040), (560, 1115), (520, 1135),
                         (470, 1105), (430, 1040), (380, 1010))]),
        ("fox_mask", [P((555, 980), (600, 940), (680, 940), (745, 980), (735, 1070),
                        (690, 1125), (620, 1120), (570, 1080))]),
        ("arm_L", [P((20, 1040), (60, 1005), (130, 1020), (150, 1080), (120, 1135), (50, 1138))]),
        ("arm_R", [P((855, 850), (890, 820), (960, 830), (1000, 880), (985, 940), (920, 945),
                     (865, 910))]),
        ("candy_bag", [P((915, 900), (965, 895), (1005, 930), (1052, 950), (1074, 1030),
                         (1066, 1105), (985, 1142), (915, 1110), (885, 1045), (900, 975),
                         (935, 935))]),
    ]
    H = head_layers()
    out = L + H[:1] + [("apple_clip", [P((655, 250), (700, 215), (760, 215), (805, 250), (800, 320),
                                 (760, 355), (700, 360), (660, 325))])] + H[1:]
    return out


def def_03():
    L = [
        ("tail", [TAIL]),
        ("leg_L", [LEG_L]),
        ("leg_R", [LEG_R]),
        ("dress_knit", [P((340, 790), (620, 790), (700, 900), (760, 1050), (790, 1250),
                          (760, 1360), (700, 1405), (300, 1405), (230, 1360), (210, 1240),
                          (250, 1080), (300, 950))]),
        ("cape", [P((190, 930), (240, 850), (330, 790), (420, 755), (520, 755), (620, 765),
                    (720, 795), (820, 855), (885, 930), (875, 985), (800, 1015), (700, 1035),
                    (560, 1045), (470, 1045), (380, 1035), (250, 1005), (195, 970))]),
        ("scarf", [P((320, 700), (380, 675), (560, 675), (660, 700), (705, 760), (685, 845),
                     (560, 855), (470, 845), (380, 855), (320, 800))]),
        ("arm_L", [P((40, 960), (120, 925), (220, 965), (300, 1000), (330, 1060), (300, 1120),
                     (220, 1150), (120, 1150), (50, 1100), (35, 1030))]),
        ("arm_R", [P((650, 980), (720, 950), (820, 960), (900, 1000), (960, 1070), (950, 1140),
                     (880, 1170), (790, 1160), (700, 1120), (650, 1060))]),
        ("basket", [P((40, 1160), (160, 1125), (265, 1115), (315, 1180), (305, 1340), (250, 1395),
                      (110, 1385), (40, 1320)),
                    P((95, 1160), (100, 1030), (150, 970), (230, 970), (268, 1030), (268, 1120),
                      (240, 1120), (235, 1040), (200, 1000), (150, 1000), (125, 1045), (125, 1160))]),
    ]
    H = head_layers()
    out = L + H[:1] + [
        ("pinecone_L", [P((150, 380), (175, 330), (220, 325), (242, 380), (235, 430),
                          (200, 458), (165, 440))]),
        ("pinecone_R", [P((778, 360), (800, 328), (845, 322), (882, 360), (876, 422),
                          (840, 458), (800, 446))]),
        ("earpom_L", [E(212, 705, 64, 60)]),
        ("earpom_R", [E(815, 680, 62, 82)]),
    ] + H[1:]
    return out


def def_04():
    # 04 构图与通用模板差异较大：大尾在右、提灯在左、坐姿靠内，单独给一套坐标
    L = [
        ("tail", [P((820, 720), (900, 640), (1040, 575), (1200, 590), (1320, 680), (1370, 850),
                    (1360, 1050), (1310, 1250), (1200, 1370), (1020, 1390), (860, 1340),
                    (760, 1250), (730, 1080), (770, 900))]),
        ("tail_ring", [P((865, 850), (1115, 835), (1125, 920), (875, 935)),
                       P((1120, 880), (1240, 880), (1260, 1200), (1255, 1490), (1175, 1495),
                         (1160, 1230), (1125, 1040), (1110, 950))]),
        ("leg_L", [P((330, 1230), (520, 1230), (535, 1450), (530, 1700), (345, 1700), (335, 1450))]),
        ("leg_R", [P((505, 1230), (740, 1230), (745, 1460), (735, 1700), (530, 1700), (520, 1450))]),
        ("dress", [P((330, 690), (640, 690), (760, 760), (800, 880), (812, 1050), (800, 1215),
                     (740, 1272), (300, 1272), (248, 1215), (245, 1060), (290, 900), (312, 780))]),
        ("robe_cape", [P((300, 720), (380, 680), (530, 690), (700, 710), (790, 760), (865, 850),
                         (860, 902), (780, 906), (680, 886), (560, 876), (450, 886), (360, 902),
                         (285, 892), (270, 840), (280, 770))]),
        ("sleeve_L", [P((185, 800), (250, 750), (330, 770), (380, 850), (390, 980), (350, 1090),
                        (290, 1132), (230, 1102), (190, 980))]),
        ("sleeve_R", [P((720, 800), (800, 780), (900, 830), (962, 920), (995, 1030), (985, 1150),
                        (940, 1230), (860, 1265), (790, 1250), (740, 1180), (730, 1050),
                        (740, 960), (700, 880))]),
        ("obi", [P((360, 840), (690, 835), (700, 910), (740, 960), (742, 1195), (620, 1200),
                   (600, 1040), (560, 1000), (545, 1050), (500, 1050), (505, 960), (430, 930),
                   (360, 900))]),
        ("lantern", [P((95, 775), (150, 760), (230, 800), (245, 880), (200, 890), (180, 810),
                       (120, 800), (105, 880), (60, 890)),
                     P((50, 900), (110, 880), (175, 880), (225, 905), (240, 1000), (225, 1100),
                       (175, 1140), (185, 1250), (205, 1345), (125, 1350), (110, 1240),
                       (105, 1140), (60, 1105), (35, 1010))]),
        ("arm_L", [P((55, 800), (95, 760), (160, 750), (220, 770), (238, 815), (215, 850),
                     (150, 860), (85, 848), (55, 828))]),
        ("arm_R", [P((835, 1070), (880, 1040), (945, 1045), (972, 1090), (945, 1135),
                     (880, 1138), (840, 1108))]),
    ]
    H = [
        ("hair_bun", [P((390, 360), (410, 280), (470, 240), (520, 200), (520, 60), (560, 28),
                        (640, 40), (650, 120), (600, 150), (640, 200), (665, 280), (650, 360),
                        (590, 395), (500, 390), (430, 380)),
                       P((600, 120), (660, 100), (710, 120), (710, 160), (650, 165), (605, 150))]),
        ("ear_L", [P((292, 310), (288, 200), (300, 110), (330, 50), (372, 45), (415, 90),
                     (435, 140), (405, 195), (392, 290), (370, 335), (320, 342))]),
        ("ear_R", [P((655, 280), (675, 170), (720, 80), (790, 40), (870, 50), (915, 130),
                     (920, 260), (885, 350), (820, 395), (740, 360), (680, 330))]),
        ("face_head", [P((300, 330), (700, 330), (900, 430), (920, 560), (880, 650), (820, 690),
                         (760, 720), (660, 745), (560, 750), (430, 740), (330, 700), (250, 640),
                         (240, 520), (260, 400))]),
        ("braid_L", [P((320, 620), (360, 605), (420, 620), (430, 670), (415, 715), (370, 735),
                       (330, 710), (310, 660))]),
        ("braid_R", [P((790, 630), (840, 605), (900, 620), (940, 680), (935, 740), (890, 765),
                       (830, 755), (800, 720), (775, 680))]),
        ("brow_L", [E(390, 412, 70, 40)]),
        ("brow_R", [E(722, 406, 86, 44)]),
        ("eye_L", [E(403, 468, 100, 92)]),
        ("eye_R", [E(698, 467, 120, 94)]),
        ("nose", [E(506, 537, 30, 20)]),
        ("mouth", [E(522, 590, 64, 38)]),
    ]
    out = L + H[:3] + [
        ("moon_hairpin", [P((675, 270), (715, 250), (770, 255), (820, 285), (825, 325),
                            (765, 320), (770, 445), (700, 445), (695, 340), (670, 315))]),
    ] + H[3:]
    return out


DEFS = {"base": def_base, "01": def_01, "02": def_02, "03": def_03, "04": def_04}


def build_mask(specs, W, H, yy, xx):
    m = np.zeros((H, W), bool)
    for s in specs:
        if s[0] == "p":
            im = Image.new("L", (W, H), 0)
            ImageDraw.Draw(im).polygon(s[1], fill=255)
            m |= np.array(im) > 0
        elif s[0] == "e":
            _, cx, cy, rx, ry = s
            m |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        elif s[0] == "r":
            _, x0, y0, x1, y1 = s
            m[y0:y1, x0:x1] = True
    for s in specs:
        if s[0] == "ex":
            im = Image.new("L", (W, H), 0)
            ImageDraw.Draw(im).polygon(s[1], fill=255)
            m &= ~(np.array(im) > 0)
    return m


def process(tag):
    src = SRC[tag]
    im = Image.open(src).convert("RGBA")
    W, H = im.size
    arr = np.array(im)
    A = arr[..., 3].astype(int)
    opaque = A > 0
    yy, xx = np.ogrid[:H, :W]
    raw_layers = DEFS[tag]()
    cheeks = CHEEKS_04 if tag == "04" else CHEEKS
    layers = [(t[0], t[1], (len(t) > 2 and t[2] == "overlay")) for t in raw_layers]
    masks = [build_mask(sp, W, H, yy, xx) & opaque for _, sp, _ in layers]

    remaining = opaque.copy()
    assigned = {}
    for (name, _, overlay), m in reversed(list(zip(layers, masks))):
        if overlay:
            assigned[name] = m.copy()
            continue
        claim = m & remaining
        assigned[name] = claim
        remaining &= ~m

    leftover = int(remaining.sum())
    print(f"[{tag}] layers={len(layers)} leftover={leftover}")
    if leftover:
        ys0, xs0 = np.where(remaining)
        print("  leftover bbox x", xs0.min(), xs0.max(), "y", ys0.min(), ys0.max())
    if leftover:
        # 按最近领地归属（仅普通图层参与）
        dists = np.full((len(layers), H, W), 1e9, np.float32)
        for i, ((_, _, overlay), m) in enumerate(zip(layers, masks)):
            if overlay:
                continue
            dists[i] = ndi.distance_transform_edt(~m)
        idx = np.argmin(dists, axis=0)
        ys, xs = np.where(remaining)
        for i, (name, _, overlay) in enumerate(layers):
            if overlay:
                continue
            sel = idx[ys, xs] == i
            if sel.any():
                yy2, xx2 = ys[sel], xs[sel]
                assigned[name][yy2, xx2] = True
                if sel.sum() > 4000:
                    print(f"   leftover-> {name}: {int(sel.sum())} px, bbox x {xx2.min()}-{xx2.max()} y {yy2.min()}-{yy2.max()}")

    # 五官挖掉区域在 face_head 内做邻域扩散补毛色
    feat_names = ["brow_L", "brow_R", "eye_L", "eye_R", "nose", "mouth"]
    feat_all = np.zeros((H, W), bool)
    for n in feat_names:
        feat_all |= assigned[n]
    feat_all &= assigned["face_head"] | feat_all
    rgb = arr[..., :3].astype(np.float32)
    rgb_fill = rgb.copy()
    mask_inp = (feat_all & ~assigned["face_head"]).astype(np.uint8) * 255
    if mask_inp.any():
        import cv2
        src = arr[..., :3].copy()
        filled = cv2.inpaint(src, mask_inp, 9, cv2.INPAINT_TELEA)
        rgb_fill[feat_all] = filled[feat_all].astype(np.float32)
    valid = np.ones(valid_shape(), bool) if False else None
    for _ in range(0):
        hole_now = feat_all & (~valid)
        if not hole_now.any():
            break
        s = np.zeros_like(rgb_fill)
        c = np.zeros(valid.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sv = np.roll(np.roll(valid, dy, 0), dx, 1)
                sr = np.roll(np.roll(rgb_fill, dy, 0), dx, 1)
                s += sr * sv[..., None]
                c += sv
        new = hole_now & (c > 0)
        if not new.any():
            break
        rgb_fill[new] = s[new] / c[new][:, None]
        valid = valid | new

    def make_rgba(mask, inpaint=False, hard=False):
        out = np.zeros((H, W, 4), np.uint8)
        m = mask & (A >= 255) if hard else mask
        out[..., :3][m] = arr[..., :3][m]
        out[..., 3][m] = A[m]
        if inpaint:
            out[..., :3][feat_all] = np.clip(rgb_fill[feat_all], 0, 255).astype(np.uint8)
            out[..., 3][feat_all] = 255
        return Image.fromarray(out, "RGBA")

    out_dir, psd_name, parts_name = OUT_DIR[tag]
    parts_dir = os.path.join(out_dir, parts_name)
    os.makedirs(parts_dir, exist_ok=True)
    psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
    ordered = [n for n, _, _ in layers]
    overlay_names = {n for n, _, ov in layers if ov}

    # 清掉旧 parts
    for f in os.listdir(parts_dir):
        if f.lower().endswith(".png"):
            os.remove(os.path.join(parts_dir, f))

    for name in ordered:
        img = make_rgba(assigned[name], inpaint=(name == "face_head"), hard=(name in overlay_names))
        bbox = img.getbbox()
        if not bbox:
            print("   EMPTY:", name)
            continue
        PixelLayer.frompil(img.crop(bbox), psd, name=name, top=bbox[1], left=bbox[0])
        img.save(os.path.join(parts_dir, name + ".png"))

    for name, (cx, cy, rx, ry) in cheeks.items():
        em = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        soft = ndi.gaussian_filter(em.astype(np.float32), sigma=5)
        soft = np.clip((soft - 0.15) / 0.85, 0, 1)
        m = em & opaque
        rgba = np.zeros((H, W, 4), np.uint8)
        rgba[..., :3][m] = arr[..., :3][m]
        rgba[..., 3][m] = (soft[m] * 255).astype(np.uint8)
        out = Image.fromarray(rgba, "RGBA")
        bbox = out.getbbox()
        if bbox:
            PixelLayer.frompil(out.crop(bbox), psd, name=name, top=bbox[1], left=bbox[0])
            out.save(os.path.join(parts_dir, name + ".png"))

    psd_path = os.path.join(out_dir, psd_name)
    psd.save(psd_path)
    print(f"[{tag}] saved {psd_path} ({os.path.getsize(psd_path)//1024} KB), parts={len(ordered)+len(cheeks)}")

    # 拼回校验
    recomp = np.zeros((H, W, 4), np.float32)
    for layer in psd.descendants():
        if not layer.is_visible():
            continue
        li = layer.topil()
        if li is None:
            continue
        la = np.array(li.convert("RGBA")).astype(np.float32)
        y0, x0 = layer.top, layer.left
        h, w = la.shape[:2]
        a = la[..., 3:4] / 255.0
        dst = recomp[y0:y0 + h, x0:x0 + w]
        dst_rgb = dst[..., :3] * dst[..., 3:4] / 255.0
        out_rgb = la[..., :3] * a + dst_rgb * (1 - a)
        out_a = la[..., 3:4] + dst[..., 3:4] * (1 - a)
        dst[..., :3] = np.where(out_a > 0, out_rgb * 255.0 / np.maximum(out_a, 1e-6), 0)
        dst[..., 3:4] = out_a
    rec = np.clip(recomp, 0, 255).astype(np.uint8)
    diff = np.abs(rec[..., :3].astype(int) - arr[..., :3].astype(int)) * (arr[..., 3:4] > 8)
    diffa = np.abs(rec[..., 3].astype(int) - arr[..., 3].astype(int))
    print(f"[{tag}] recompose: max rgb diff {int(diff.max())}, max alpha diff {int(diffa.max())}")

    # 自检拼版
    names = ordered + list(cheeks.keys())
    cols, cell = 6, 300
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 24)), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        p = os.path.join(parts_dir, name + ".png")
        if not os.path.exists(p):
            continue
        img = Image.open(p).convert("RGBA")
        bb = img.getbbox()
        if bb:
            img = img.crop(bb)
        bg = Image.new("RGBA", img.size, (235, 235, 235, 255))
        dd = ImageDraw.Draw(bg)
        s = 24
        for y0 in range(0, img.height, s):
            for x0 in range(0, img.width, s):
                if (x0 // s + y0 // s) % 2 == 0:
                    dd.rectangle([x0, y0, x0 + s - 1, y0 + s - 1], fill=(205, 205, 205, 255))
        bg.alpha_composite(img)
        bg.thumbnail((cell - 8, cell - 8))
        x, y = (i % cols) * cell, (i // cols) * (cell + 24)
        sheet.paste(bg.convert("RGB"), (x + 4, y + 20))
        d.text((x + 6, y + 4), name, fill=(20, 20, 20))
    sheet.save(os.path.join(WORK, f"{tag}_sheet.png"))


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    tags = list(DEFS) if arg == "all" else [arg]
    for t in tags:
        process(t)