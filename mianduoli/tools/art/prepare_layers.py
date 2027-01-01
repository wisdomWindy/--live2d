# -*- coding: utf-8 -*-
"""Stage 3 (art): 遮挡补画 + 生成层（眼睑皮/闭眼睫毛弧/眉毛/张口各层/高光层）+ 组装最终分层 PSD。

输入: work/art/layers/*.png (split_layers.py)
输出: model/mianduoli_layers.psd   (最终可编辑分层源文件, 约 55 层)
      model/parts/*.png            (每层 PNG, 与 PSD 内一致)
      work/art/sheet_final.png     (逐层拼版自检)
      work/art/rest_preview.png    (按 PSD 默认可见状态拼回的静帧)
Run: python tools/art/prepare_layers.py
"""
import os, math, json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ART = os.path.join(ROOT, "work", "art")
LD = os.path.join(ART, "layers")
OUT_PSD_DIR = os.path.join(ROOT, "model")
PARTS_DIR = os.path.join(OUT_PSD_DIR, "parts")
os.makedirs(PARTS_DIR, exist_ok=True)
SRC = os.path.join(ROOT, "work", "gen", "cand2_hq.png")

# ---------------------------------------------------------------------------
# 最终 PSD 层序（由后到前 / PSD 由底到顶）
# ---------------------------------------------------------------------------
ORDER = [
    "hair-back",
    "ear-r", "ear-l", "ear-tuft-r", "ear-tuft-l",
    "petticoat",
    "leg-r", "leg-l", "shoe-r", "shoe-l",
    "arm-r", "arm-l",
    "dress", "dress-lace", "apron-belt", "pouch", "pouch-bow",
    "bell", "bell-pom-r", "bell-pom-l",
    "neck", "collar-r", "collar-l", "neck-ribbon",
    "face",
    "eyelid-skin-r", "eyelid-skin-l",
    "eyewhite-r", "iris-r", "eye-hl-r", "eyewhite-l", "iris-l", "eye-hl-l",
    "cheek-r", "cheek-l", "nose",
    "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue",
    "mouth-close", "mouth-o",
    "eye-lidlow-r", "eye-lidlow-l",
    "eyelash-r", "eyelash-l",
    "hair-near-eye",            # 从脸部层拆出的眼周贴脸刘海发梢（压在眼睑之上，闭眼时留在原处）
    "eyebrow-l", "eyebrow-r",
    "hair-side-r", "hair-bang-center", "hair-horn", "hair-bang-l", "hair-side-l",
    "headband",
    "bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail",
]

GEN = {"eyelid-skin-r", "eyelid-skin-l", "eye-hl-r", "eye-hl-l", "mouth-skin", "mouth-inner", "mouth-teeth",
       "mouth-tongue", "mouth-o", "eyelash-r", "eyelash-l", "eye-lidlow-r", "eye-lidlow-l",
       "hair-near-eye", "eyebrow-l", "eyebrow-r"}

# 眼睛几何（与 split_layers.py 保持一致）
# closed: 闭眼时上睫毛弧线中心线的二次贝塞尔（外眼角->弧顶->内眼角），与旧 gen_eye_lid 同一条弧
EYES = {
    "r": dict(cx=575.0, cy=553.0, iris=(576.0, 557.0, 46.5, 47.0),
              closed=((504.0, 579.0), (566.0, 540.0), (630.0, 572.0))),
    "l": dict(cx=800.0, cy=552.0, iris=(786.0, 557.0, 46.0, 47.0),
              closed=((733.0, 571.0), (800.0, 538.0), (867.0, 580.0))),
}
LASH_TOP_Y = 466.0          # 上睑皮肤块顶边（额头皮肤内、眼白上方，避开刘海露后发的孔洞）
BLOCK_XPAD = 12             # 上睑皮肤块左右各比眼白多出的宽度（羽化）
EYE_XPAD = 20               # 眨眼曲线在眼白宽度左右各多算的像素
LIDLOW_H = 18.0             # 下眼睑皮肤条高度：只需盖住闭眼 8px 上抬 + 底部柔边，绝不能向下铺到脸颊/下巴
MOUTH_CX, MOUTH_CY = 686.0, 626.0


def load_layers():
    L = {}
    for n in ORDER:
        if n in GEN:
            continue
        p = os.path.join(LD, n + ".png")
        L[n] = np.array(Image.open(p).convert("RGBA"))
    return L


def union_mask(L, names, thr=10):
    u = np.zeros(next(iter(L.values())).shape[:2], bool)
    for n in names:
        if n in L:
            u |= L[n][..., 3] > thr
    return u


def extend_rgb(rgba):
    """Fill RGB outside alpha>0 with the nearest visible pixel colour."""
    a = rgba[..., 3] > 16
    rgb = rgba[..., :3].astype(np.float32)
    if a.all():
        return rgb
    idx = ndi.distance_transform_edt(~a, return_distances=False, return_indices=True)
    return rgb[idx[0], idx[1]]


def inpaint_layer(rgba, fill_mask, radius=9, src_rgb=None):
    """Paint `fill_mask` pixels of the layer by inpainting from its visible pixels."""
    src = (extend_rgb(rgba) if src_rgb is None else src_rgb).astype(np.uint8)
    inp_mask = (fill_mask.astype(np.uint8) * 255)
    filled = cv2.inpaint(src, inp_mask, radius, cv2.INPAINT_TELEA)
    out = rgba.copy()
    out[..., :3][fill_mask] = filled[fill_mask]
    out[..., 3][fill_mask] = 255
    return out


def poly_mask(shape, pts):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    return np.array(im) > 0


def ellipse_mask(shape, cx, cy, rx, ry):
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


# =====================================================================
#  遮挡补画（underpaint）：被上层挡住的区域也画完整
# =====================================================================
def underpaint(L):
    H, W = next(iter(L.values())).shape[:2]
    fg = np.zeros((H, W), bool)
    for n in ORDER:
        if n in L:
            fg |= L[n][..., 3] > 8

    def hidden_above(name, thr=8):
        i = ORDER.index(name)
        u = np.zeros((H, W), bool)
        for n in ORDER[i + 1:]:
            if n in L:
                u |= L[n][..., 3] > thr
        return u          # covered by some layer in front of `name`

    def do(name, target, radius=11, src_rgb=None):
        fill = target & fg & hidden_above(name) & (L[name][..., 3] <= 16)
        if not fill.any():
            print("  inpaint", name, "0 px"); return
        if name == "dress":
            # 用小半径多次，避免蓝色大面积糊成一片
            L[name] = inpaint_layer(L[name], fill, radius, src_rgb)
        else:
            L[name] = inpaint_layer(L[name], fill, radius, src_rgb)
        print(f"  inpaint {name:14s} +{int(fill.sum()):6d} px")

    # ---- 后发：整个后脑勺发量 + 颈侧发束 ----
    hb_full = poly_mask((H, W), [
        (332, 430), (337, 340), (365, 270), (430, 200), (500, 140), (590, 100), (680, 92), (760, 96),
        (830, 125), (890, 170), (960, 270), (1005, 295), (1035, 350), (1042, 420), (1028, 470),
        (1000, 520), (960, 560), (900, 640), (888, 700), (888, 802), (772, 802), (765, 672),
        (700, 672), (676, 672), (620, 672), (610, 802), (500, 802), (508, 660), (470, 620),
        (420, 570), (380, 520), (345, 495), (322, 455)])
    do("hair-back", hb_full, 15)
    # ---- 耳朵根部（塞进头发下面的一截）----
    do("ear-r", poly_mask((H, W), [(452, 498), (548, 505), (552, 590), (470, 612)]), 9)
    do("ear-l", poly_mask((H, W), [(816, 500), (884, 505), (884, 602), (805, 602)]), 9)
    # ---- 腿：裙子下面的大腿 ----
    do("leg-r", poly_mask((H, W), [(510, 1215), (654, 1215), (654, 1300), (510, 1300)]), 9)
    do("leg-l", poly_mask((H, W), [(712, 1215), (852, 1215), (852, 1300), (712, 1300)]), 9)
    # ---- 鞋：袜子下面的一截鞋口 ----
    do("shoe-r", poly_mask((H, W), [(480, 1460), (682, 1460), (682, 1512), (480, 1512)]), 7)
    do("shoe-l", poly_mask((H, W), [(700, 1460), (894, 1460), (894, 1512), (700, 1512)]), 7)
    # ---- 衬裙：蕾丝下面的部分 ----
    do("petticoat", poly_mask((H, W), [(394, 1130), (996, 1130), (996, 1215), (394, 1215)]), 9)
    # ---- 连衣裙：领子/腰带/小包/蕾丝/手臂盖住的部分 ----
    dm = (L["dress"][..., 3] > 16).astype(np.uint8)
    dm2 = cv2.dilate(dm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0
    do("dress", dm2, 12)
    # ---- 蕾丝：小包背后 ----
    do("dress-lace", poly_mask((H, W), [(866, 1092), (1006, 1112), (1006, 1248), (866, 1248)]), 9)
    # ---- 脖子：下巴底下 / 领子背后 ----
    do("neck", poly_mask((H, W), [(596, 644), (752, 644), (752, 766), (596, 766)]), 11)
    # ---- 脸：刘海下的额头和两鬓 ----
    face_full = poly_mask((H, W), [(500, 392), (868, 392), (876, 470), (874, 560), (857, 641), (800, 682),
                                   (735, 697), (680, 700), (615, 694), (560, 674), (515, 642), (496, 560),
                                   (496, 470)])
    do("face", face_full, 16, src_rgb=extend_rgb(L["face"]))
    # ---- 发卷/发箍/蝴蝶结：向被上层遮挡一侧外扩 4px，给摆动留重叠 ----
    for n in ("hair-side-r", "hair-bang-center", "hair-horn", "hair-bang-l", "hair-side-l",
              "headband", "bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail",
              "ear-tuft-r", "ear-tuft-l"):
        m = (L[n][..., 3] > 16).astype(np.uint8)
        m2 = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
        do(n, m2, 5)


# =====================================================================
#  生成层
# =====================================================================
def bezier(p0, p1, p2, n=160):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1], t))
    return out


def stroke_tapered(draw, pts, radius_at, fill, scale=4):
    for x, y, t in pts:
        r = radius_at(t) * scale
        cx, cy = x * scale, y * scale
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def gen_eyelid_skin(L, side, H, W):
    """眼睑皮肤层：取完整脸部皮肤（RGB 先向外延展，避免透明像素发黑），柔化后按椭圆羽化。
    仅作眼球背后的纯皮肤底（旧版画在这里的双眼皮褶已拆成独立 eye-crease-* 层，随眨眼单独移动）。"""
    e = EYES[side]
    cx, cy = e["cx"], e["cy"]
    rx, ry = 92.0, 78.0
    box = (int(cx - rx - 8), int(cy - ry - 8), int(cx + rx + 8), int(cy + ry + 8))
    x0, y0, x1, y1 = box
    face = L["face"][y0:y1, x0:x1]
    rgb = extend_rgb(face).astype(np.float32)
    blurred = cv2.GaussianBlur(rgb, (0, 0), 8.0)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - (cx - x0)) / rx) ** 2 + ((yy - (cy - y0)) / ry) ** 2)
    mix = np.clip((1.02 - d) / 0.30, 0, 1); mix = mix * mix * (3 - 2 * mix)
    out_rgb = rgb * (1 - mix[..., None]) + blurred * mix[..., None]
    feather = np.clip((1.04 - d) / 0.16, 0, 1); feather = feather * feather * (3 - 2 * feather)
    # 严格裁剪到该眼的眼白/虹膜支撑区（= 眼球窗口内非头发像素），避免溢出到耳朵/鬓发上
    support = L[f"eyewhite-{side}"][y0:y1, x0:x1, 3] > 0
    big_ell = ((xx - (cx - x0)) / 92.0) ** 2 + ((yy - (cy - y0)) / 78.0) ** 2 <= 1.0
    support = ndi.binary_dilation(support, np.ones((3, 3), bool)) & big_ell
    feather = np.where(support, np.maximum(feather, 1.0), 0.0)
    arr = np.dstack([np.clip(out_rgb, 0, 255), np.clip(feather * 255, 0, 255)]).astype(np.uint8)
    full = np.zeros((H, W, 4), np.uint8)
    full[y0:y1, x0:x1] = arr
    return full


# ---------------------------------------------------------------------------
#  商业级眨眼分层 + 共用几何曲线
#  * eyelash-*    上眼睑：原图上睫毛（从 eyewhite 层抽出）+ 上方一整块与脸部同色的皮肤
#  * eye-lidlow-* 下眼睑：眼睛下缘一条皮肤（RGB = face+cheek 的局部合成色）
#  这两层的几何曲线（b_rest / yL / strip_top / drop / rise）由 eye_geometry 统一算出并写入
#  model/eye_curves.json，build_mianduoli.py 的眨眼变形器用同一份数据，保证静帧与运动一致。
# ---------------------------------------------------------------------------
CLOSED_BEZ_N = 600


def closed_y_at(side, xs, ctrl_y=None):
    """闭眼上睫毛弧中心线 y(x)（二次贝塞尔 + 两端按切线线性延伸，覆盖整个眼白宽度）。"""
    p0, p1, p2 = EYES[side]["closed"]
    if ctrl_y is not None:
        p1 = (p1[0], ctrl_y)
    ts = np.linspace(0.0, 1.0, CLOSED_BEZ_N)
    bx = (1 - ts) ** 2 * p0[0] + 2 * (1 - ts) * ts * p1[0] + ts ** 2 * p2[0]
    by = (1 - ts) ** 2 * p0[1] + 2 * (1 - ts) * ts * p1[1] + ts ** 2 * p2[1]
    xs = np.asarray(xs, dtype=np.float64)
    out = np.interp(xs, bx, by)
    lo = xs < bx[0]
    if lo.any():
        out[lo] = by[0] + (xs[lo] - bx[0]) * (by[1] - by[0]) / (bx[1] - bx[0])
    hi = xs > bx[-1]
    if hi.any():
        out[hi] = by[-1] + (xs[hi] - bx[-1]) * (by[-1] - by[-2]) / (bx[-1] - bx[-2])
    return out


def eye_geometry(L, side):
    """从眼白层量出每只眼的眨眼曲线（全部以 x 为自变量的采样数组，x 范围 = 眼白宽度 ± EYE_XPAD）。"""
    ew = L[f"eyewhite-{side}"]
    a = ew[..., 3]
    ys, xs_all = np.where(a > 24)
    x0, x1 = int(xs_all.min()), int(xs_all.max())
    cols = np.arange(x0, x1 + 1)
    top = np.array([np.where(a[:, x] > 40)[0].min() for x in cols], np.float64)
    bot = np.array([np.where(a[:, x] > 40)[0].max() for x in cols], np.float64)
    # 棕色上睫毛掩码（见 lash_mask）：列顶端 = 睁眼上睫毛顶边
    rgb = ew[..., :3].astype(np.int32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    br = (r + g + b) / 3.0
    hard = (a > 100) & (br < 165) & (r > g + 6) & (g >= b - 4)
    lash_top = np.full(len(cols), np.nan)
    for i, x in enumerate(cols):
        col = np.where(hard[:, x])[0]
        if len(col):
            lash_top[i] = col.min()
    # 上睑皮肤块下边界 b_rest(x)：有睫毛处 = 睫毛顶边，无睫毛处（眼白圆角）= 眼白顶边 + 1；先取最小值滤波再平滑，
    # 保证平滑后不会落到睫毛/眼白里面盖住睁眼的任何像素
    b_raw = np.where(np.isnan(lash_top), top + 1.0, lash_top)
    b_s = ndi.gaussian_filter1d(ndi.minimum_filter1d(b_raw, 5, mode="nearest"), 3.0, mode="nearest")
    # 下眼睑条顶边：眼白底边向外放宽再平滑，保证不压到睁眼眼球底缘
    strip_s = ndi.gaussian_filter1d(ndi.maximum_filter1d(bot + 0.8, 5, mode="nearest"), 2.5, mode="nearest")

    xs = np.arange(x0 - EYE_XPAD, x1 + EYE_XPAD + 1, dtype=np.float64)
    b_rest = np.interp(xs, cols, b_s)
    strip_top = np.interp(xs, cols, strip_s)
    # 闭眼线：经过原眼角的浅 ∪ 弧（中点在眼白下缘上方 30px），闭眼睑线落在眼眶下三分之一、不贴嘴；
    # 下睑上升改为「后半段才快速收边」（见 build_mianduoli.bind_eye_blink），半睁 0.5 时下睑仍在原位，
    # 虹膜下缘保持完整圆弧；闭眼末段下睑才上抬约 32px 与上睑会合。
    p0, p1, p2 = EYES[side]["closed"]
    mid_x = 0.5 * (p0[0] + p2[0])
    target_mid = float(np.interp(mid_x, xs, strip_top)) - 30.0
    ctrl_y = (target_mid - 0.25 * p0[1] - 0.25 * p2[1]) / 0.5
    yL = closed_y_at(side, xs, ctrl_y=ctrl_y)
    drop = yL - b_rest                      # 上睑每列下移量：闭眼时块底边恰好落到闭眼线 yL
    rise = strip_top - (yL - 2.0)           # 下睑每列上移量：闭眼时顶边伸到闭眼线下方 lash 背后收边
    return dict(side=side, x0=x0, x1=x1, xs=xs, b_rest=b_rest, strip_top=strip_top,
                yL=yL, drop=drop, rise=rise)


def lash_mask(ew):
    """从 eyewhite 层提取上睫毛：实心棕色像素 + 1.5px 内的抗锯齿边缘（保住原 RGBA 与柔边）。"""
    a = ew[..., 3]
    rgb = ew[..., :3].astype(np.int32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    br = (r + g + b) / 3.0
    hard = (a > 100) & (br < 165) & (r > g + 6) & (g >= b - 4)
    near = ndi.binary_dilation(hard, np.ones((5, 5), bool))
    soft = (a > 0) & near & ((r - b) > 4) & (br < 235)
    return soft


def clean_face_rgb(L, blur=0.8):
    """脸部局部皮肤 RGB：皮肤像素保留原画局部明暗/腮红；发色粉红/轮廓描边等非皮肤像素用最近邻皮肤色填充并轻微柔化。
    供新眼睑层上色 —— 静止时与脸部原画几乎逐像素一致，移动时不会把刘海粉/描边颜色带到眼皮上。"""
    face = L["face"]
    a = face[..., 3]
    rgb = face[..., :3].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = (a > 240) & ((r - g) < 28) & (g > 180) & ((r - b) < 45)
    interior = ndi.binary_erosion(skin, np.ones((3, 3), bool))
    idx = ndi.distance_transform_edt(~interior, return_distances=False, return_indices=True)
    out = rgb.copy()
    bad = ~skin
    out[bad] = rgb[idx[0], idx[1]][bad]
    return cv2.GaussianBlur(out, (0, 0), blur)


def erase_baked_lash_from_face(L):
    """清除 face 底层里被原画上方睫毛压住的深色睫毛像素：这些像素不属于会随眨眼移动的 eyelash 层，
    若不清理，闭眼/半睁时上睑皮肤块滑走后会在额头留下深色残点。"""
    face = L["face"]
    a = face[..., 3]
    rgb = face[..., :3].astype(np.float32)
    lum = rgb.mean(2)
    zone = np.zeros(a.shape, bool)
    zone[445:548, 465:905] = True
    lash_like = zone & (a > 80) & (lum < 178) & (rgb[..., 0] >= rgb[..., 2] - 4)
    m = ndi.binary_dilation(lash_like, np.ones((3, 3), bool)) & zone & (a > 80)
    if m.any():
        clean = clean_face_rgb(L)
        face2 = face.copy()
        face2[..., :3][m] = np.clip(clean[m], 0, 255).astype(np.uint8)
        L["face"] = face2
    print("baked lash remnants cleaned from face:", int(m.sum()))


def skin_support(L, side):
    """新眼睑层允许覆盖的皮肤区域：脸部（含补画）内 + 眼球支撑区（避免盖到脸外的耳朵/头发）。"""
    return (L["face"][..., 3] > 8) | ndi.binary_dilation(L[f"eyewhite-{side}"][..., 3] > 8, np.ones((5, 5), bool))


def extract_face_pink_to_layer(L):
    """把脸部层里贴着眼睛的粉红刘海发梢（含描边、烘焙眉毛）整块拆到独立层 `hair-near-eye`。
    face 下方补成纯皮肤。这样上眼睑皮肤块可以整块不透明（静止时发梢盖在它上面，逐像素与原画一致）；
    闭眼时皮肤块下滑盖住眼球，发梢留在原处，不会露出额头色块或把粉色拖进眼皮。"""
    face = L["face"]
    a = face[..., 3]
    r, g, b = [face[..., i].astype(int) for i in range(3)]
    core = (a > 20) & ((r - g) >= 24) & (r > 140) & (b > 80)
    lab, n = ndi.label(core)
    zone = np.zeros(a.shape, bool)
    zone[458:546, 465:911] = True
    ids = np.unique(lab[core & zone])
    ids = ids[ids > 0]
    keep = np.isin(lab, ids)
    # 只拆「静止时真正露在外面」的发梢：被眼球/原上睫毛/高光盖住的像素留在 face 底层，不能跑到眼球上面
    covered = np.zeros(a.shape, bool)
    for n in ("eyewhite-r", "iris-r", "eye-hl-r", "eyewhite-l", "iris-l", "eye-hl-l"):
        if n in L:
            covered |= L[n][..., 3] > 12
    core_vis = keep & ~covered
    # 只保留与外露发梢相连的部分（同连通域）
    lab2, n2 = ndi.label(core_vis)
    ids2 = np.unique(lab2[core_vis & zone])
    keep = np.isin(lab2, ids2[ids2 > 0]) & ~covered
    # 含 2px 外扩的全原像素：外扩落在纯皮肤上，覆盖后与原画逐像素一致（无抠图毛边）
    keep = ndi.binary_dilation(keep, np.ones((5, 5), bool)) & (a > 0) & ~covered
    over = np.zeros_like(face)
    over[keep] = face[keep]
    # face 在眼周外侧有 alpha=0 的孔洞，原画那里露出的是 hair-back 的粉发：一并放进覆盖层，
    # 否则不透明的上睑皮肤块会把孔洞盖成浅色竖条。
    hb = L["hair-back"]
    holes = (a < 40) & zone & (hb[..., 3] > 8) & ~keep & ~covered
    over[holes] = hb[holes]
    src_rgb = extend_rgb(face).astype(np.uint8)
    filled = cv2.inpaint(src_rgb, (keep.astype(np.uint8) * 255), 7, cv2.INPAINT_TELEA)
    face2 = face.copy()
    face2[..., :3][keep] = filled[keep]
    L["face"] = face2
    ys, xs = np.where(keep | holes)
    print("hair-near-eye extracted: %d px (face tips %d + face holes %d), bbox x %d..%d y %d..%d" % (
        len(ys), int(keep.sum()), int(holes.sum()), xs.min(), xs.max(), ys.min(), ys.max()))
    return over


def gen_eyelash(L, side, H, W, geo):
    """上眼睑层（商业级眨眼的上半）：
      * 下缘边界 = b_rest(x)（有睫毛处贴睫毛顶边，眼角圆角处贴眼白顶边）
      * 边界上方到 LASH_TOP_Y 是一整块与脸部同色的皮肤（整块不透明，RGB = 脸部纯皮肤色；
        盖住眼周的刘海发梢已拆到 hair-near-eye 压在它上面），向下移动时整块皮肤下压，不压扁睫毛
      * 下缘边界下方叠上从 eyewhite 抽出的原图上睫毛（含外眼角长睫毛尾）
    绑定里：上睑皮肤顶部被钉住拉伸，睫毛与皮肤块按列下移 drop(x)，闭眼时块底边恰好落在闭眼弧 yL 上。
    """
    ew = L[f"eyewhite-{side}"]
    xs = geo["xs"]
    face_rgb = clean_face_rgb(L)  # full-canvas 脸部局部皮肤 RGB
    yy = np.arange(H, dtype=np.float64)[:, None]
    xx = np.arange(W, dtype=np.float64)[None, :]
    b_cols = np.interp(np.arange(W, dtype=np.float64), xs, geo["b_rest"])[None, :]
    # 上睑皮肤块蒙版：整个矩形区域不透明（无孔洞），左右超出眼白 8px 羽化，顶部 8px 羽化，下缘 1px 抗锯齿
    x0, x1 = geo["x0"], geo["x1"]
    ax = np.clip((xx - (x0 - 8.0)) / 4.0, 0, 1) * np.clip(((x1 + 8.0) - xx) / 4.0, 0, 1)
    ay = np.clip(b_cols - yy + 0.5, 0, 1)                      # 下边界 1px 抗锯齿
    at = np.clip(yy - LASH_TOP_Y + 0.5, 0, 1)                  # 顶边 1px 抗锯齿（RGB 与 face 同色，无需羽化）
    a_block = ax * ay * at
    block = np.dstack([face_rgb, np.clip(a_block * 255, 0, 255)]).astype(np.uint8)
    # 原图上睫毛：只保留与主睫毛连通的最大连通域；原画眼角处游离的小睫毛/下睫毛碎点眨眼时会变成漂浮短线，直接剔除
    m0 = lash_mask(ew)
    lab_m, n_m = ndi.label(m0, np.ones((3, 3), bool))
    if n_m > 1:
        areas_m = ndi.sum(m0, lab_m, range(1, n_m + 1))
        m = lab_m == (int(np.argmax(areas_m)) + 1)
    else:
        m = m0
    lash = ew.copy()
    lash[..., 3] = np.where(m, ew[..., 3], 0).astype(np.uint8)
    # 关键：把抽走的上睫毛从静态 eyewhite 层擦除，避免眨眼/半睁时原地残留断断续续的深色睫毛碎屑
    ew_clean = ew.copy()
    ew_clean[..., 3][m] = 0
    # 同时擦掉眼白层自带的深色眼线碎边：眨眼时它们不会随睫毛/眼睑移动，半睁/闭眼会在眼角露出漂浮小短线
    lum = ew_clean[..., :3].astype(np.int32).sum(2) / 3.0
    ew_clean[..., 3][lum < 178] = 0
    L[f"eyewhite-{side}"] = ew_clean
    return np.array(Image.alpha_composite(Image.fromarray(block, "RGBA"), Image.fromarray(lash, "RGBA")))


def gen_eye_lidlow(L, side, H, W, geo):
    """下眼睑层（商业级眨眼的下半）：眼睛下方一条皮肤（高 LIDLOW_H，向下羽化）。
    RGB 取 face + 该侧 cheek 的局部合成色，睁眼静帧时与原图无差异；闭眼时顶边升到闭眼弧线下方会合。"""
    xs = geo["xs"]
    x_s0, x_s1 = xs[0], xs[-1]
    # 用原画脸部原始 RGB（保证静止时条带与眼下脸颊/腮红/下颌线逐像素一致，不出现浅色矩形补丁）；
    # 仅 face alpha 透明处回退到 clean_face_rgb 的邻域肤色，避免透明像素 RGB 发黑。
    raw_face = extend_rgb(L["face"]).astype(np.float32)
    clean_face = clean_face_rgb(L)
    fa = (L["face"][..., 3:4].astype(np.float32) / 255.0)
    face_rgb = raw_face * fa + clean_face * (1.0 - fa)
    cheek = L[f"cheek-{side}"].astype(np.float32)
    ca = cheek[..., 3:4] / 255.0
    comp_rgb = face_rgb * (1 - ca) + cheek[..., :3] * ca
    yy = np.arange(H, dtype=np.float32)[:, None]
    xx = np.arange(W, dtype=np.float32)[None, :]
    st_cols = np.interp(np.arange(W, dtype=np.float32), xs, geo["strip_top"])[None, :]
    ax = np.clip((xx - x_s0) / 10.0, 0, 1) * np.clip((x_s1 - xx) / 10.0, 0, 1)
    ay_top = np.clip(yy - st_cols + 0.5, 0, 1)                 # 顶边 1px 抗锯齿（贴眼白底缘）
    ay_bot = np.clip((st_cols + LIDLOW_H - yy) / 5.0, 0, 1)    # 底部 5px 柔边（不再向下延伸覆盖脸颊）
    ay_bot = ay_bot * ay_bot * (3 - 2 * ay_bot)
    body = ndi.binary_erosion(L["face"][..., 3] > 200, np.ones((5, 5), bool)) | ndi.binary_dilation(L[f"eyewhite-{side}"][..., 3] > 8, np.ones((5, 5), bool))
    a = ax * ay_top * ay_bot * body
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = np.clip(comp_rgb, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return out


def gen_eyebrow(L, side, H, W):
    """细细的浅棕色弯眉（柔边）；固定色 + 蒙版。"""
    S = 4
    m_im = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(m_im)
    if side == "r":    # 角色右眉（画面左，靠近脸中线的内侧）
        pts = bezier((556, 495), (588, 474), (624, 484))
    else:              # 角色左眉（画面右）
        pts = bezier((782, 494), (756, 472), (730, 487))
    stroke_tapered(d, pts, lambda t: 0.8 + 1.9 * (math.sin(math.pi * t) ** 0.6), 255, S)
    a = np.array(m_im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255.0
    a = cv2.GaussianBlur(a, (0, 0), 0.7)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3] = (158, 106, 90)
    out[..., 3] = np.clip(a * 165 * 1.0, 0, 255).astype(np.uint8)
    return out


def split_eye_highlight(L, side, H, W):
    """把虹膜里的白色高光拆成独立层（可做高光滞后/果冻眼），虹膜底补画完整。"""
    name = f"iris-{side}"
    iris = L[name]
    # 清掉虹膜层外游离的孤立深色杂点（原画边角睫毛残点，眨眼时不会被睑肤覆盖会露出漂浮短线）
    lab_a, n_a = ndi.label(iris[..., 3] > 40)
    if n_a > 1:
        areas = ndi.sum(iris[..., 3] > 40, lab_a, range(1, n_a + 1))
        keep_a = int(np.argmax(areas)) + 1
        iris = iris.copy()
        iris[..., 3][lab_a != keep_a] = 0
        L[name] = iris
    a = iris[..., 3] > 200
    a_in = ndi.binary_erosion(a, np.ones((5, 5), bool))     # 避开虹膜外缘的抗锯齿白边
    rgb = iris[..., :3].astype(np.int32)
    mn = rgb.min(2); mx = rgb.max(2); sat = mx - mn
    hl = a_in & (mn >= 220) & (sat <= 30)
    # 只保留面积 >= 8 的连通块（去掉杂点）
    lab, n = ndi.label(hl)
    keep = np.zeros_like(hl)
    for i in range(1, n + 1):
        comp = lab == i
        if int(comp.sum()) >= 8:
            keep |= comp
    hl = ndi.binary_closing(keep, np.ones((3, 3), bool)) & a_in & (mn >= 200) & (sat <= 45)
    hl = ndi.binary_fill_holes(hl) & a
    # 高光层：颜色取最近纯高光像素（边缘是白/浅色而非黑色），柔边 alpha
    soft = np.clip(ndi.gaussian_filter(hl.astype(np.float32), 0.75) * 1.35, 0, 1)
    idx = ndi.distance_transform_edt(~(hl & a), return_distances=False, return_indices=True)
    hl_rgb = iris[..., :3][idx[0], idx[1]]
    hl_layer = np.dstack([hl_rgb, np.where(a, np.clip(soft * 255, 0, 255), 0).astype(np.uint8)])
    hl_layer[..., 3][hl] = 255
    # 虹膜底补画：先把 alpha 向外延展再 inpaint，覆盖高光及其柔边
    src = extend_rgb(iris).astype(np.uint8)
    hole = ndi.binary_dilation(soft > 0.04, np.ones((3, 3), bool)) & a
    filled = cv2.inpaint(src, (hole.astype(np.uint8) * 255), 6, cv2.INPAINT_TELEA)
    iris_new = iris.copy()
    iris_new[..., :3][hole] = filled[hole]
    L[name] = iris_new
    return hl_layer


def draw_mouth_open(H, W):
    """张口：分别渲染 口腔(含唇缘线) / 上牙 / 舌头 三层 RGBA（超采样 RGB 画布 + 独立 alpha 蒙版，缩回后无黑边噪点）。"""
    S = 4
    cx = MOUTH_CX
    hw = 27.0
    top_y, open_h = 625.0, 36.0

    def top(t):  # t in [-1,1]
        return top_y - 3.0 * (t * t)

    def bot(t):
        return top_y + open_h * math.sqrt(max(0.0, 1 - (t * 0.96) ** 2))

    bx0, by0, bx1, by1 = int(cx - 42), int(top_y - 12), int(cx + 42), int(top_y + open_h + 14)
    bw, bh = bx1 - bx0, by1 - by0
    size = (bw * S, bh * S)

    def PV(x, y):
        return ((x - bx0) * S, (y - by0) * S)

    # ---- 口腔（渐变 + 唇缘线）----
    poly = [PV(cx + t * hw, top(t)) for t in np.linspace(-1, 1, 81)] + \
           [PV(cx + t * hw, bot(t)) for t in np.linspace(1, -1, 81)]
    cav_rgb = Image.new("RGB", size, (128, 56, 54))
    cd = ImageDraw.Draw(cav_rgb)
    for yy in range(bh * S):
        gy = by0 + yy / S
        f = float(np.clip((gy - top_y) / open_h, 0, 1))
        cd.line([(0, yy), (bw * S, yy)], fill=(int(112 + 78 * f), int(48 + 56 * f), int(48 + 50 * f)))
    cav_m = Image.new("L", size, 0)
    ImageDraw.Draw(cav_m).polygon(poly, fill=255)
    ew = int(2.2 * S)
    od = ImageDraw.Draw(cav_rgb); om = ImageDraw.Draw(cav_m)
    od.line(poly + [poly[0]], fill=(96, 44, 38), width=ew, joint="curve")
    om.line(poly + [poly[0]], fill=255, width=ew, joint="curve")

    # ---- 舌头 ----
    tx, ty = cx, top_y + 24.5
    tg_rgb = Image.new("RGB", size, (240, 150, 138))
    td = ImageDraw.Draw(tg_rgb)
    tg_m = Image.new("L", size, 0)
    tm = ImageDraw.Draw(tg_m)
    tbox = (*PV(tx - 17, ty - 10.5), *PV(tx + 17, ty + 11.5))
    td.ellipse(tbox, fill=(240, 150, 138)); tm.ellipse(tbox, fill=255)
    td.ellipse((*PV(tx - 7, ty - 5), *PV(tx + 7, ty + 0.5)), fill=(255, 196, 184))

    # ---- 上牙（窄窄的一条小白边 + 两颗门牙中缝）----
    th_rgb = Image.new("RGB", size, (255, 250, 245))
    th_m = Image.new("L", size, 0)
    tp = [PV(cx + t * 0.62 * hw, top(t) + 0.8) for t in np.linspace(-1, 1, 30)]
    tp += [PV(cx + t * 0.62 * hw, top(t) + 7.0) for t in np.linspace(1, -1, 30)]
    ImageDraw.Draw(th_m).polygon(tp, fill=255)
    thd = ImageDraw.Draw(th_rgb)
    for sx in (-12, 12):
        tt = sx / (0.62 * hw)
        thd.line([PV(cx + sx, top(tt) + 0.8), PV(cx + sx, top(tt) + 7.0)], fill=(226, 206, 200), width=S)

    def finish(rgb_im, m_im):
        rgb_s = np.array(rgb_im.resize((bw, bh), Image.LANCZOS))
        a_s = np.array(m_im.resize((bw, bh), Image.LANCZOS))
        full = np.zeros((H, W, 4), np.uint8)
        full[by0:by1, bx0:bx1, :3] = rgb_s
        full[by0:by1, bx0:bx1, 3] = a_s
        return full

    return {"inner": finish(cav_rgb, cav_m), "teeth": finish(th_rgb, th_m), "tongue": finish(tg_rgb, tg_m)}


def make_mouth_parts(L, H, W):
    """mouth-skin / mouth-inner / mouth-teeth / mouth-tongue（口腔、牙、舌是独立渲染层，互不挖洞）。"""
    parts = draw_mouth_open(H, W)
    inner, teeth, tongue = parts["inner"], parts["teeth"], parts["tongue"]
    # 牙和舌头只允许出现在口腔轮廓内侧（被唇缘线包裹）
    er = cv2.erode(inner[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    teeth[..., 3] = np.minimum(teeth[..., 3], er)
    tongue[..., 3] = np.minimum(tongue[..., 3], er)

    # 嘴部皮肤盖片：取完整脸部皮肤（RGB 向外延展），外缘椭圆羽化，挖掉开口
    pad = 64
    bx0, by0, bx1, by1 = int(MOUTH_CX - pad), int(MOUTH_CY - pad + 2), int(MOUTH_CX + pad), int(MOUTH_CY + pad - 2)
    face_rgba = L["face"]
    h, w = by1 - by0, bx1 - bx0
    rgb = extend_rgb(face_rgba)[by0:by1, bx0:bx1]
    yy2, xx2 = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx2 - (MOUTH_CX - bx0)) / (pad - 6)) ** 2 + ((yy2 - (MOUTH_CY - by0)) / (pad - 12)) ** 2)
    feather = np.clip((1.03 - d) / 0.22, 0, 1); feather = feather * feather * (3 - 2 * feather)
    skin_full = np.zeros((H, W, 4), np.uint8)
    skin_full[by0:by1, bx0:bx1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    skin_full[by0:by1, bx0:bx1, 3] = (255 * feather).astype(np.uint8)
    op = cv2.dilate((inner[..., 3] > 30).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    skin_full[..., 3][op] = 0
    return {
        "mouth-skin": skin_full,
        "mouth-inner": inner,
        "mouth-teeth": teeth,
        "mouth-tongue": tongue,
    }


def make_mouth_o(L, H, W):
    """小圆口 'o'（说话中间态）：柔边皮肤片 + 圆口（RGB/蒙版分开渲染）。"""
    S = 4
    cx, cy = MOUTH_CX, 631.0
    pad = 56
    bx0, by0, bx1, by1 = int(cx - pad), int(cy - pad), int(cx + pad), int(cy + pad)
    h, w = by1 - by0, bx1 - bx0
    face_rgba = L["face"]
    rgb = extend_rgb(face_rgba)[by0:by1, bx0:bx1].astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - (cx - bx0)) / 86.0) ** 2 + ((yy - (cy - by0)) / 50.0) ** 2)
    radial = np.clip((1.06 - d) / 0.22, 0, 1); radial = radial * radial * (3 - 2 * radial)
    o_rgb = Image.new("RGB", (w * S, h * S), (124, 54, 50))
    od = ImageDraw.Draw(o_rgb)
    o_m = Image.new("L", (w * S, h * S), 0)
    om = ImageDraw.Draw(o_m)
    rx, ry = 13.0, 15.5
    cxs, cys = (cx - bx0) * S, (cy - by0) * S
    box_ = (cxs - rx * S, cys - ry * S, cxs + rx * S, cys + ry * S)
    od.ellipse(box_, fill=(124, 54, 50)); om.ellipse(box_, fill=255)
    brd = int(2.4 * S)
    od.ellipse(box_, outline=(82, 38, 32), width=brd); om.ellipse(box_, outline=255, width=brd)
    od.ellipse((cxs - 7.5 * S, cys + 2 * S, cxs + 7.5 * S, cys + 11 * S), fill=(236, 140, 130))
    o_rgb_s = np.array(o_rgb.resize((w, h), Image.LANCZOS)).astype(np.float32)
    o_a = np.array(o_m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
    out_a = np.clip(radial + o_a * (1 - radial), 0, 1)
    out_rgb = rgb * (1 - o_a[..., None]) + o_rgb_s * o_a[..., None]
    full = np.zeros((H, W, 4), np.uint8)
    full[by0:by1, bx0:bx1, :3] = np.clip(out_rgb, 0, 255).astype(np.uint8)
    full[by0:by1, bx0:bx1, 3] = (out_a * 255).astype(np.uint8)
    return full


def main():
    L = load_layers()
    H, W = L["face"].shape[:2]
    print("== extract hair tips resting on the face around the eyes ==")
    L["hair-near-eye"] = extract_face_pink_to_layer(L)
    print("== underpaint ==")
    underpaint(L)
    print("== clean baked lash remnants from face ==")
    erase_baked_lash_from_face(L)
    print("== generated layers ==")
    eye_curves = {}
    for side in ("r", "l"):
        geo = eye_geometry(L, side)
        eye_curves[side] = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in geo.items()}
        L[f"eyelid-skin-{side}"] = gen_eyelid_skin(L, side, H, W)
        L[f"eyelash-{side}"] = gen_eyelash(L, side, H, W, geo)
        L[f"eye-lidlow-{side}"] = gen_eye_lidlow(L, side, H, W, geo)
        L[f"eyebrow-{side}"] = gen_eyebrow(L, side, H, W)
        L[f"eye-hl-{side}"] = split_eye_highlight(L, side, H, W)
    with open(os.path.join(OUT_PSD_DIR, "eye_curves.json"), "w", encoding="utf-8") as fh:
        json.dump(eye_curves, fh, ensure_ascii=False, indent=1)
    print("saved eye_curves.json")
    L.update(make_mouth_parts(L, H, W))
    L["mouth-o"] = make_mouth_o(L, H, W)
    L["mouth-close"] = L["mouth-close"]  # from split

    # ---------------- write parts + PSD ----------------
    for f in os.listdir(PARTS_DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(PARTS_DIR, f))
    psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
    missing = [n for n in ORDER if n not in L]
    if missing:
        raise SystemExit("missing layers: %s" % missing)
    for n in ORDER:
        arr = L[n]
        Image.fromarray(arr, "RGBA").save(os.path.join(PARTS_DIR, n + ".png"))
        bbox = Image.fromarray(arr, "RGBA").getbbox()
        if not bbox:
            print("  EMPTY layer:", n); continue
        PixelLayer.frompil(Image.fromarray(arr, "RGBA").crop(bbox), psd, name=n, top=bbox[1], left=bbox[0])
    psd_path = os.path.join(OUT_PSD_DIR, "mianduoli_layers.psd")
    psd.save(psd_path)
    print("saved", psd_path, os.path.getsize(psd_path) // 1024, "KB, layers:", len(ORDER))

    # ---------------- recompose check (PSD, covers hidden as in the rig's rest state) ----------------
    COVERS = {"mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue", "mouth-o"}
    recomp = np.zeros((H, W, 4), np.float32)
    for layer in psd.descendants():
        if layer.name in COVERS:
            continue
        li = layer.topil()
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
    src = np.array(Image.open(SRC).convert("RGB")).astype(np.int32)
    diff = np.abs(rec[..., :3].astype(np.int32) - src).mean(axis=2) * (rec[..., 3] > 128)
    print("PSD recompose vs art: mean abs diff %.3f, p99 %.2f, max %.1f" % (diff[diff > 0].mean(), np.percentile(diff[rec[..., 3] > 128], 99), diff.max()))
    Image.fromarray(rec, "RGBA").save(os.path.join(ART, "rest_preview.png"))
    # white bg preview
    wbg = Image.new("RGB", (W, H), (255, 255, 255)); wbg.paste(Image.fromarray(rec, "RGBA"), (0, 0), Image.fromarray(rec, "RGBA"))
    wbg.save(os.path.join(ART, "rest_preview_white.png"))

    # ---------------- contact sheet ----------------
    cols, cell = 7, 210
    rows = (len(ORDER) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 20)), (242, 242, 242))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 13)
    except Exception:
        font = None
    for i, n in enumerate(ORDER):
        img = Image.fromarray(L[n], "RGBA")
        bb = img.getbbox()
        if bb:
            img = img.crop(bb)
        bgc = Image.new("RGBA", max(img.size, (8, 8)), (222, 222, 232, 255))
        bgc.alpha_composite(img)
        bgc.thumbnail((cell - 6, cell - 6))
        x, y = (i % cols) * cell, (i // cols) * (cell + 20)
        sheet.paste(bgc.convert("RGB"), (x + 3, y + 18))
        d.text((x + 4, y + 3), n, fill=(10, 10, 10), font=font)
    sheet.save(os.path.join(ART, "sheet_final.png"))


if __name__ == "__main__":
    main()