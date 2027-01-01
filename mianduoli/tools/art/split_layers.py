# -*- coding: utf-8 -*-
"""Stage 2 (art): 绵朵莉 1373x1717 立绘 -> 语义分层（部件 PNG + PSD，PSD 为可编辑源文件）。

流程沿用商业级 Live2D 拆分原则：
  1. 由后到前给每个运动单元一个“领地”（多边形/椭圆并集，可带排除），前景先认领不透明像素；
  2. 没被任何领地覆盖的散像素按最近领地归属，保证拼回与原图逐像素一致；
  3. 眼睛 / 嘴 / 腮红 / 鼻 / 眼睑 / 闭眼睫毛线 等精细层在图内单独切分或程序绘制；
  4. 每层另做“遮挡补画”（underpaint），被上层挡住的部分也画完整（见 underpaint 函数）。

Run:  python tools/art/split_layers.py
Out:  work/art/base_rgba.png, work/art/layers/<name>.png, model/mianduoli_layers.psd,
      work/art/claim_map.png, work/art/sheet.png, work/art/recompose_diff.txt
"""
import os, sys, math, json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "work", "gen", "cand2_hq.png")
OUT = os.path.join(ROOT, "work", "art")
LAYER_DIR = os.path.join(OUT, "layers")
os.makedirs(LAYER_DIR, exist_ok=True)


def P(*pts): return ("p", list(pts))
def E(cx, cy, rx, ry): return ("e", cx, cy, rx, ry)
def R(x0, y0, x1, y1): return ("r", x0, y0, x1, y1)
def EX(*pts): return ("ex", list(pts))


# =====================================================================
#  领地定义（由后到前 / bottom -> top）。仅包含“从画面直接切分”的图层。
#  名字约定：-l = 角色左（画面右），-r = 角色右（画面左）。
# =====================================================================
def specs():
    L = []
    # ---- 后发 / 耳朵 / 耳根棕色绒团 ----
    L.append(("hair-back", [
        P((332, 430), (337, 340), (365, 270), (430, 200), (500, 140), (590, 100), (680, 92), (760, 96),
          (830, 125), (890, 170), (960, 270), (1000, 292), (1035, 350), (1042, 420), (1020, 470),
          (1000, 520), (960, 560), (900, 640), (880, 700), (888, 800), (772, 800), (765, 680),
          (700, 700), (680, 700), (620, 700), (610, 800), (500, 800), (508, 660), (470, 620),
          (420, 570), (380, 520), (345, 495), (322, 455)),
    ]))
    L.append(("ear-r", [P((236, 602), (300, 562), (380, 532), (445, 510), (486, 504), (494, 545), (490, 588),
                          (445, 607), (395, 628), (335, 642), (266, 646), (236, 630))]))
    L.append(("ear-l", [P((874, 520), (920, 492), (985, 490), (1060, 516), (1125, 547), (1157, 580), (1152, 620),
                          (1100, 646), (1030, 660), (955, 647), (893, 620), (870, 565))]))
    L.append(("ear-tuft-r", [P((392, 640), (428, 612), (470, 608), (520, 620), (546, 650), (540, 692), (500, 714),
                              (450, 714), (410, 697), (386, 665))]))
    L.append(("ear-tuft-l", [P((856, 632), (890, 614), (940, 620), (988, 640), (992, 678), (960, 704), (915, 702),
                              (874, 684), (848, 660))]))
    # ---- 裙摆 / 腿 / 鞋 ----
    L.append(("petticoat", [P((390, 1205), (520, 1195), (700, 1190), (860, 1192), (985, 1185), (1000, 1200),
                              (988, 1250), (930, 1288), (860, 1303), (780, 1312), (700, 1317), (610, 1313),
                              (540, 1300), (470, 1280), (420, 1250), (392, 1233))]))
    L.append(("leg-r", [P((515, 1285), (648, 1285), (642, 1370), (650, 1420), (648, 1470), (654, 1522),
                          (500, 1522), (502, 1470), (505, 1420), (515, 1370))]))
    L.append(("leg-l", [P((716, 1288), (848, 1288), (840, 1370), (862, 1420), (858, 1470), (864, 1522),
                          (715, 1522), (718, 1470), (722, 1420), (722, 1370))]))
    L.append(("shoe-r", [P((480, 1515), (520, 1500), (640, 1500), (680, 1525), (687, 1590), (678, 1650),
                           (655, 1684), (540, 1686), (490, 1668), (473, 1610), (473, 1550))]))
    L.append(("shoe-l", [P((698, 1515), (740, 1500), (860, 1500), (892, 1525), (897, 1590), (888, 1650),
                           (865, 1686), (750, 1686), (703, 1668), (692, 1610), (692, 1550))]))
    # ---- 手臂（整条：泡泡袖 + 袖口 + 手）----
    L.append(("arm-r", [P((500, 812), (472, 801), (440, 818), (400, 858), (360, 888), (336, 940), (340, 985),
                          (305, 985), (302, 1010), (240, 1040), (234, 1075), (280, 1114), (352, 1112),
                          (400, 1088), (420, 1062), (470, 1055), (512, 1040), (542, 1000), (558, 960),
                          (562, 900), (548, 850), (530, 820))]))
    L.append(("arm-l", [P((838, 815), (883, 801), (925, 818), (960, 858), (1000, 888), (1025, 940), (1021, 985),
                          (1055, 980), (1060, 1010), (1130, 1035), (1138, 1075), (1090, 1114), (1020, 1112),
                          (975, 1088), (955, 1062), (905, 1055), (868, 1040), (838, 1000), (822, 960),
                          (818, 900), (826, 850))]))
    # ---- 连衣裙（含斜挎带）/ 蕾丝下摆 / 腰带 / 小包 / 蝴蝶结 / 铃铛 ----
    L.append(("dress", [P((528, 795), (560, 780), (800, 780), (840, 795), (846, 860), (838, 930), (845, 985),
                         (900, 1040), (965, 1090), (992, 1130), (962, 1160), (900, 1175), (845, 1182),
                         (700, 1192), (520, 1182), (450, 1172), (420, 1132), (430, 1095), (470, 1050),
                         (520, 990), (535, 930), (540, 860))]))
    L.append(("dress-lace", [P((388, 1128), (410, 1100), (520, 1090), (640, 1086), (760, 1086), (850, 1090),
                               (960, 1105), (1000, 1150), (995, 1215), (940, 1235), (860, 1245), (760, 1240),
                               (680, 1248), (600, 1245), (520, 1240), (445, 1225), (400, 1185))]))
    L.append(("apron-belt", [P((534, 940), (700, 928), (840, 922), (842, 980), (720, 996), (640, 996), (535, 982))]))
    L.append(("pouch", [P((758, 1035), (790, 1022), (860, 1020), (930, 1034), (968, 1060), (972, 1140),
                          (958, 1205), (900, 1218), (830, 1215), (775, 1195), (752, 1130), (752, 1075))]))
    L.append(("pouch-bow", [P((850, 1165), (893, 1160), (894, 1247), (862, 1242), (852, 1200)),
                            P((895, 1160), (928, 1164), (928, 1205), (906, 1214), (896, 1200))]))
    L.append(("bell", [E(687, 816, 56, 55), E(688, 770, 18, 15),
                       P((652, 855), (662, 852), (648, 906), (634, 900)),
                       P((700, 852), (712, 856), (740, 902), (724, 906))]))
    L.append(("bell-pom-r", [E(635, 913, 30, 27)]))
    L.append(("bell-pom-l", [E(731, 918, 33, 31)]))
    # ---- 脖子 / 领子 / 领结 ----
    L.append(("neck", [P((606, 688), (742, 686), (740, 748), (700, 752), (645, 754), (606, 742))]))
    L.append(("collar-r", [P((612, 700), (575, 714), (540, 733), (506, 758), (516, 790), (545, 814), (592, 817),
                             (642, 802), (670, 776), (662, 740), (642, 712))]))
    L.append(("collar-l", [P((735, 740), (744, 712), (770, 700), (800, 712), (836, 729), (860, 759), (854, 790),
                             (820, 810), (785, 802), (748, 776))]))
    L.append(("neck-ribbon", [P((636, 697), (737, 693), (712, 730), (691, 770), (677, 762), (660, 730))]))
    # ---- 脸 ----
    L.append(("face", [P((498, 458), (870, 458), (873, 560), (856, 640), (800, 681), (735, 696), (680, 699),
                         (615, 693), (560, 673), (515, 641), (497, 560))]))
    # ---- 头发前部 ----
    L.append(("hair-side-r", [P((337, 335), (420, 325), (470, 290), (520, 268), (560, 262), (592, 300),
                                (597, 380), (590, 440), (600, 470), (575, 508), (540, 530), (480, 542),
                                (430, 520), (385, 502), (362, 468), (338, 432), (324, 400), (330, 362))]))
    L.append(("hair-bang-center", [P((592, 300), (640, 268), (690, 256), (740, 266), (772, 300), (780, 350),
                                     (770, 405), (746, 446), (716, 472), (680, 490), (640, 500), (604, 486),
                                     (586, 450), (577, 410), (580, 360))]))
    L.append(("hair-horn", [P((546, 255), (552, 215), (575, 194), (606, 192), (624, 210), (622, 250),
                              (612, 286), (595, 310), (570, 306), (548, 286))]))
    L.append(("hair-bang-l", [P((764, 330), (790, 292), (850, 285), (890, 320), (902, 370), (900, 420),
                                (880, 465), (840, 492), (805, 470), (780, 435), (764, 385))]))
    L.append(("hair-side-l", [P((960, 290), (1005, 300), (1035, 345), (1043, 420), (1025, 465), (995, 492),
                                (960, 520), (928, 515), (905, 492), (893, 450), (898, 405), (905, 370),
                                (930, 335), (950, 315))]))
    # ---- 发箍 / 蝴蝶结 ----
    L.append(("headband", [P((436, 320), (455, 270), (500, 220), (560, 175), (630, 148), (700, 144), (770, 164),
                             (840, 200), (895, 245), (942, 310), (926, 312), (890, 268), (850, 245), (800, 212),
                             (740, 190), (680, 184), (620, 192), (560, 224), (500, 278), (462, 322))]))
    L.append(("bow-wing-r", [P((792, 39), (825, 36), (865, 52), (893, 80), (906, 115), (902, 160), (890, 200),
                               (872, 226), (850, 222), (820, 200), (792, 180), (776, 150), (768, 110),
                               (770, 80), (780, 55))]))
    L.append(("bow-wing-l", [P((926, 200), (950, 190), (980, 188), (1005, 200), (1028, 225), (1050, 255),
                               (1060, 278), (1050, 290), (1010, 288), (975, 293), (945, 290), (924, 270),
                               (918, 235))]))
    L.append(("bow-knot", [P((878, 185), (900, 178), (922, 185), (928, 215), (922, 240), (905, 252),
                             (885, 245), (874, 220))]))
    L.append(("bow-tail", [P((876, 248), (920, 250), (945, 300), (938, 312), (915, 295), (884, 262))]))
    return L


# ---------------- 精细五官区域（从画面内切分，不参与领地竞争）----------------
EYE_R = dict(center=(575, 553), rx=84, ry=75)          # 角色右眼（画面左）
EYE_L = dict(center=(800, 552), rx=82, ry=75)          # 角色左眼（画面右）
IRIS_R = (576.0, 557.0, 46.5, 47.0)
IRIS_L = (786.0, 557.0, 46.0, 47.0)
MOUTH_BOX = (648, 606, 726, 646)                       # 嘴线搜索框
NOSE_BOX = (662, 566, 706, 602)
CHEEK_R = (556, 603, 44, 17)
CHEEK_L = (802, 601, 44, 17)


def build_mask(shapes, W, H, yy, xx):
    m = np.zeros((H, W), bool)
    for s in shapes:
        if s[0] == "p":
            im = Image.new("L", (W, H), 0)
            ImageDraw.Draw(im).polygon([tuple(p) for p in s[1]], fill=255)
            m |= np.array(im) > 0
        elif s[0] == "e":
            _, cx, cy, rx, ry = s
            m |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        elif s[0] == "r":
            _, x0, y0, x1, y1 = s
            m[y0:y1, x0:x1] = True
    for s in shapes:
        if s[0] == "ex":
            im = Image.new("L", (W, H), 0)
            ImageDraw.Draw(im).polygon([tuple(p) for p in s[1]], fill=255)
            m &= ~(np.array(im) > 0)
    return m


def make_bg_and_alpha(im):
    """纯白背景 -> alpha；轮廓边缘按亮度估计软 alpha，其余全不透明。"""
    H, W = im.shape[:2]
    mn = im.min(2).astype(int); mx = im.max(2).astype(int)
    white = ((mn >= 248) & ((mx - mn) <= 10)).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(white, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    fg = ~bg
    # soft alpha on the 2px band inside the silhouette
    dist = ndi.distance_transform_edt(fg)
    band = fg & (dist <= 2.0)
    a = np.ones((H, W), np.float32)
    a[bg] = 0.0
    est = np.clip((252.0 - mn) / (252.0 - 150.0), 0.25, 1.0)
    a[band] = est[band]
    return bg, fg, a


def crop_rgba(arr, mask, alpha):
    out = np.zeros((arr.shape[0], arr.shape[1], 4), np.uint8)
    out[..., :3][mask] = arr[..., :3][mask]
    out[..., 3][mask] = np.clip(alpha[mask] * 255, 0, 255).astype(np.uint8)
    return out


def main():
    im = np.array(Image.open(SRC).convert("RGB"))
    H, W = im.shape[:2]
    yy, xx = np.ogrid[:H, :W]
    bg, fg, alpha = make_bg_and_alpha(im)

    # save base RGBA
    base = np.dstack([im, np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    Image.fromarray(base, "RGBA").save(os.path.join(OUT, "base_rgba.png"))

    layer_specs = specs()
    names = [s[0] for s in layer_specs]
    masks = [build_mask(sp, W, H, yy, xx) & fg for _, sp in layer_specs]
    remaining = fg.copy()
    assigned = {}
    for (name, _), m in reversed(list(zip(layer_specs, masks))):   # front -> back claiming
        claim = m & remaining
        assigned[name] = claim
        remaining &= ~m
    leftover = int(remaining.sum())
    print("leftover px:", leftover)
    if leftover:
        ys, xs = np.where(remaining)
        print("  bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
        # nearest claimed layer
        names_f = [n for n in names]
        dists = np.full((len(names_f), H, W), 1e9, np.float32)
        for i, n in enumerate(names_f):
            dists[i] = ndi.distance_transform_edt(~assigned[n])
        idx = np.argmin(dists, axis=0)
        for i, n in enumerate(names_f):
            sel = remaining & (idx == i)
            if sel.any():
                assigned[n] |= sel

    # ---------- eyes: 眼睛窗口内按像素颜色分解（头发/睫毛/虹膜/眼白），不再用领地硬切 ----------
    def eye_window(c):
        m = ((xx - c["center"][0]) / c["rx"]) ** 2 + ((yy - c["center"][1]) / c["ry"]) ** 2 <= 1.0
        return m & fg

    # 粉色头发像素：只认“被头发领地认领过”的粉色像素，避免误伤腮红/眼白
    R_, G_, B_ = im[..., 0].astype(int), im[..., 1].astype(int), im[..., 2].astype(int)
    pinkish = (R_ - G_ >= 22) & (G_ >= 165) & (B_ >= 150) & (R_ >= 215)
    hair_names = ("hair-bang-center", "hair-bang-l", "hair-side-r", "hair-side-l")
    hair_claim = np.zeros((H, W), bool)
    for hn in hair_names:
        hair_claim |= assigned[hn]
    hair_zone = hair_claim & pinkish
    hair_zone = hair_zone | (ndi.binary_fill_holes(hair_zone) & hair_claim)   # 卷发内部的高光
    eye_r_m = eye_window(EYE_R) & ~hair_zone
    eye_l_m = eye_window(EYE_L) & ~hair_zone
    for em in (eye_r_m, eye_l_m):
        assigned["face"] &= ~em
        for hn in hair_names:
            assigned[hn] &= ~em

    def split_iris_auto(eye_mask):
        rgb = im.astype(np.int32)
        Rr, Gg, Bb = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        mn = rgb.min(2); mx = rgb.max(2); sat = mx - mn
        blueish = (Bb >= Rr + 8) & (Bb >= 105) & (Rr < 240)
        mint = (Gg >= 190) & (Bb >= 188) & (Rr <= 232) & (Gg >= Rr - 4)
        seed = eye_mask & (blueish | mint) & ~((mn >= 238) & (sat <= 20))
        seed = ndi.binary_opening(seed, np.ones((2, 2), bool))
        lab, n = ndi.label(seed)
        sizes = ndi.sum(seed, lab, range(1, n + 1))
        comp = lab == (int(np.argmax(sizes)) + 1)
        comp = ndi.binary_closing(comp, np.ones((5, 5), bool))
        comp = ndi.binary_fill_holes(comp) & eye_mask
        # 1px 抗锯齿边：向外吃掉非棕色(睫毛)的混合像素，不吃进睫毛
        dil = ndi.binary_dilation(comp, np.ones((3, 3), bool)) & eye_mask
        brown = (Rr > Bb + 6) & (Rr < 232)
        comp = comp | (dil & ~brown)
        iris_mask = comp
        ys, xs = np.where(iris_mask)
        cx_, cy_ = xs.mean(), ys.mean()
        rx_, ry_ = (xs.max() - xs.min()) / 2.0, (ys.max() - ys.min()) / 2.0
        # 眼白底色：虹膜外圈亮肤色中位，向外圈略变暗（裁剪到 0..255）
        ring = eye_mask & ~ndi.binary_dilation(iris_mask, np.ones((3, 3), bool)) & (mn >= 200) & (sat <= 40)
        cream = np.median(rgb[ring], axis=0).astype(np.float32)
        d = np.sqrt(((xx - cx_) / max(rx_, 1e-3)) ** 2 + ((yy - cy_) / max(ry_, 1e-3)) ** 2).astype(np.float32)
        t = np.clip(d, 0, 1.15)[..., None]
        fill = cream[None, None, :] * (1.02 - 0.05 * t)
        base_rgb = im.astype(np.float32).copy()                  # 眼白层：保留原画（含睫毛），虹膜处补底色
        base_rgb[iris_mask] = fill[iris_mask]
        base_u8 = np.clip(base_rgb, 0, 255).astype(np.uint8)
        eyewhite = np.dstack([base_u8, np.where(eye_mask, np.clip(alpha * 255, 0, 255), 0).astype(np.uint8)])
        iris_u8 = np.dstack([im, np.where(iris_mask, np.clip(alpha * 255, 0, 255), 0).astype(np.uint8)])
        return eyewhite, iris_u8, (float(cx_), float(cy_), float(rx_), float(ry_))

    eyewhite_r, iris_r, geo_r = split_iris_auto(eye_r_m)
    eyewhite_l, iris_l, geo_l = split_iris_auto(eye_l_m)
    print("iris geo r:", [round(v, 1) for v in geo_r], " l:", [round(v, 1) for v in geo_l])

    # ---------- overlays: cheek / nose / mouth line ----------
    # 约定：每层 RGB 直接用原画（alpha=0 处也保留原画颜色），只用 alpha 控制形状 ——
    # 这样任何羽化/抗锯齿边缘都不会出现“黑边/白点噪波”。
    arr = im.astype(np.float32)

    def soft_ellipse(cx, cy, rx, ry, sigma=4.0, thr=0.2):
        em = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        soft = ndi.gaussian_filter(em.astype(np.float32), sigma=sigma)
        soft = np.clip((soft - thr) / (1.0 - thr), 0, 1)
        return em, soft

    def overlay_from_art(cx, cy, rx, ry, sigma=4.0, thr=0.2):
        em, soft = soft_ellipse(cx, cy, rx, ry, sigma, thr)
        rgba = np.dstack([im, np.zeros((H, W), np.uint8)])
        rgba[..., 3] = np.where(em & fg, soft * 255, 0).astype(np.uint8)
        return rgba

    cheek_r = overlay_from_art(*CHEEK_R, sigma=3.5, thr=0.18)
    cheek_l = overlay_from_art(*CHEEK_L, sigma=3.5, thr=0.18)
    # keep only skin-coloured pixels in the blush patches (no iris/lash/eyewhite spill)
    for ck in (cheek_r, cheek_l):
        rgb = ck[..., :3].astype(int)
        skin_like = (rgb[..., 0] > 228) & (rgb[..., 1] > 190) & (rgb[..., 2] > 180) & ((rgb[..., 0] - rgb[..., 2]) < 62)
        ck[..., 3] = np.where(skin_like, ck[..., 3], 0).astype(np.uint8)

    # nose: tiny dash, copy patch with feather
    nx0, ny0, nx1, ny1 = NOSE_BOX
    ncx, ncy = (nx0 + nx1) / 2.0, (ny0 + ny1) / 2.0
    nm, nsoft = soft_ellipse(ncx, ncy, 20, 13, sigma=3.0, thr=0.15)
    nose = np.dstack([im, np.zeros((H, W), np.uint8)])
    nose[..., 3] = np.where(nm & fg, nsoft * 255, 0).astype(np.uint8)

    # mouth: extract the darker stroke inside MOUTH_BOX from art
    mx0, my0, mx1, my1 = MOUTH_BOX
    box = np.zeros((H, W), bool); box[my0:my1, mx0:mx1] = True
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    stroke = box & fg & (r < 236) & ((r - g) > 30) & (g < 190) & (b < 190)
    stroke = cv2.dilate(stroke.astype(np.uint8), np.ones((3, 3), np.uint8), 1) > 0
    stroke &= box & fg
    # keep soft alpha from art（只落在 stroke 附近 2px 内）
    mouth_alpha = np.clip(ndi.gaussian_filter(stroke.astype(np.float32), 0.9) * 1.5, 0, 1)
    stroke_zone = ndi.binary_dilation(stroke, np.ones((5, 5), bool))
    mouth_line = np.dstack([im, np.zeros((H, W), np.uint8)])
    mouth_line[..., 3] = np.where(fg & stroke_zone, mouth_alpha * 255, 0).astype(np.uint8)

    # face layer: 完整皮肤底（眼/鼻/嘴被挖掉的位置用周围皮肤补画）
    # 先把非肤色像素替换成肤色中位，避免 inpaint 从睫毛/头发/虹膜取色造成暗色渗入
    inp_all = nm | stroke | eye_r_m | eye_l_m
    src_i = im.astype(np.int32)
    skin_like = ((src_i[..., 0] > 232) & (src_i[..., 1] > 196) & (src_i[..., 2] > 185)
                 & ((src_i[..., 0] - src_i[..., 1]) < 20) & ((src_i[..., 0] - src_i[..., 2]) > 5)
                 & ((src_i[..., 0] - src_i[..., 2]) < 75) & fg)
    med = np.median(src_i[skin_like], axis=0).astype(np.uint8)
    clean = im.copy(); clean[~skin_like] = med
    filled = cv2.inpaint(clean, (inp_all.astype(np.uint8) * 255), 9, cv2.INPAINT_TELEA)
    face_mask = assigned["face"] | inp_all
    face_rgba = np.dstack([im, np.zeros((H, W), np.uint8)])
    face_rgba[..., :3][inp_all] = filled[inp_all]
    face_rgba[..., 3] = np.where(face_mask, np.clip(alpha * 255, 0, 255), 0).astype(np.uint8)

    # ---------- assemble art layers ----------
    layers = {}   # name -> RGBA uint8 (full canvas)

    def art_layer(name):
        return crop_rgba(im, assigned[name], alpha)

    for name in names:
        if name in ("face",):
            layers[name] = face_rgba
        else:
            layers[name] = art_layer(name)

    # overwrite eyes
    layers["eyewhite-r"] = eyewhite_r
    layers["iris-r"] = iris_r
    layers["eyewhite-l"] = eyewhite_l
    layers["iris-l"] = iris_l
    layers["cheek-r"] = cheek_r
    layers["cheek-l"] = cheek_l
    layers["nose"] = nose
    layers["mouth-close"] = mouth_line

    # ---------- dump + debug ----------
    for n, rgba in layers.items():
        Image.fromarray(rgba, "RGBA").save(os.path.join(LAYER_DIR, n + ".png"))

    rng = np.random.RandomState(5)
    pal = rng.randint(50, 255, (len(names) + 1, 3)).astype(np.uint8)
    vis = np.full((H, W, 3), 255, np.uint8)
    for i, n in enumerate(names):
        vis[assigned[n]] = pal[i]
    vis[(alpha > 0.4) & (~assigned_union(assigned))] = (0, 0, 0)
    Image.fromarray(vis).resize((W // 2, H // 2), Image.NEAREST).save(os.path.join(OUT, "claim_map.png"))

    # recompose check
    rec = np.zeros((H, W, 3), np.float32); ra = np.zeros((H, W), np.float32)
    fi = names.index("face")
    order = names[:fi + 1] + ["eyewhite-r", "iris-r", "eyewhite-l", "iris-l", "cheek-r", "cheek-l", "nose",
                              "mouth-close"] + names[fi + 1:]
    for n in order:
        rgba = layers[n].astype(np.float32)
        a = rgba[..., 3] / 255.0
        rec = rgba[..., :3] * a[..., None] + rec * (1 - a[..., None])
        ra = a + ra * (1 - a)
    rec_rgb = np.where(ra[..., None] > 0, rec / np.maximum(ra[..., None], 1e-6), 255)
    diff = np.abs(rec_rgb - im.astype(np.float32)).mean(axis=2)
    solid = ra > 0.5
    diff_solid = diff[solid]
    msg = f"recompose mean abs diff (solid px): {diff_solid.mean():.3f}, p99: {np.percentile(diff_solid, 99):.2f}, max {diff_solid.max():.1f}"
    print(msg)
    # where are the biggest errors
    big = (diff > 25) & solid
    print("px with diff>25:", int(big.sum()))
    if big.any():
        ys, xs = np.where(big)
        print("  bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
    open(os.path.join(OUT, "recompose_diff.txt"), "w").write(msg + "\n")

    # contact sheet
    cols, cell = 6, 230
    all_names = [n for n in order if layers[n][..., 3].max() > 0]
    rows = (len(all_names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)), (240, 240, 240))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 14)
    except Exception:
        font = None
    for i, n in enumerate(all_names):
        img = Image.fromarray(layers[n], "RGBA")
        bb = img.getbbox()
        img = img.crop(bb)
        bgc = Image.new("RGBA", img.size, (215, 215, 225, 255))
        bgc.alpha_composite(img)
        bgc.thumbnail((cell - 6, cell - 6))
        x, y = (i % cols) * cell, (i // cols) * (cell + 22)
        sheet.paste(bgc.convert("RGB"), (x + 3, y + 19))
        d.text((x + 4, y + 3), n, fill=(10, 10, 10), font=font)
    sheet.save(os.path.join(OUT, "sheet.png"))
    print("layers:", len(all_names))


def assigned_union(assigned):
    u = None
    for m in assigned.values():
        u = m.copy() if u is None else (u | m)
    return u


if __name__ == "__main__":
    main()