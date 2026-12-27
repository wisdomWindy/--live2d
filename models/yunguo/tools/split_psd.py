# -*- coding: utf-8 -*-
"""
云果立绘 → Live2D 分层 PSD
输入: model/textures/yunguo_base.png (1373x1717 RGBA 透明底)
输出: model/yunguo_layers.psd  (图层由后到前，名称即 Cubism Editor 部件名)
      model/parts/*.png        (各部件独立透明 PNG，同画布坐标)
      tools/layers_sheet.png   (自检用图层拼版，可忽略)

切分思路：按角色结构定义多边形区域（由后到前），每个不透明像素归入最靠前的区域；
脸颊腮红为复制型叠加层（不改动底层脸部）。这样拼回后的整图与原立绘逐像素一致。
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "model", "textures", "yunguo_base.png")
OUT_PSD = os.path.join(ROOT, "model", "yunguo_layers.psd")
OUT_PARTS = os.path.join(ROOT, "model", "parts")
OUT_SHEET = os.path.join(ROOT, "tools", "layers_sheet.png")

im = Image.open(SRC).convert("RGBA")
W, H = im.size
arr = np.array(im)
R, G, B, A = [arr[..., i].astype(int) for i in range(4)]
opaque = A > 0


def poly(points):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return np.array(m) > 0


def ellipse(cx, cy, rx, ry):
    yy, xx = np.ogrid[:H, :W]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


skin_like = (R > 230) & (G > 190) & (B > 150)

# ---------------- 由后到前的分割图层 ----------------
# (name, mask, 是否参与像素归属切分)
layers = []

# 1 后发：整个头部发团的大轮廓（脸、耳、前发、辫子、发结都在它前面）
back_hair = poly([(300, 150), (1030, 150), (1030, 620), (960, 690), (900, 720),
                  (880, 770), (800, 740), (480, 740), (440, 780), (330, 780),
                  (300, 720)])
layers.append(("back_hair", back_hair, True))

# 2 尾巴
tail = poly([(850, 760), (1120, 760), (1260, 860), (1260, 1320), (1000, 1345),
             (820, 1300), (760, 1140), (800, 1000), (840, 880)])
layers.append(("tail", tail, True))

# 3/4 左右腿（含袜子、短靴、鞋花）——在裙子后面
layers.append(("leg_L", poly([(498, 1080), (646, 1080), (646, 1660), (498, 1660)]), True))
layers.append(("leg_R", poly([(634, 1080), (818, 1080), (818, 1660), (634, 1660)]), True))

# 5 躯干服装（衬衫领口 + 背带围裙裙）——在手臂后面；排除尾巴的亮橙色像素
dress = poly([(340, 650), (890, 650), (930, 780), (955, 900), (950, 1080),
              (940, 1170), (360, 1170), (340, 1085), (385, 930), (440, 800)])
tail_orange = (R > 195) & (G > 70) & (G < 205) & (B < 145) & ((R - B) > 80)
yy, xx = np.ogrid[:H, :W]
tail_like = tail_orange & (xx > 790) & (yy > 760)  # 尾巴只在画面右侧
layers.append(("dress_body", dress & (~tail_like), True))

# 6/7 左右手臂（袖子 + 手）——在裙子前面；边界按袖口/裙边逐行取点
arm_L = poly([(574, 672), (548, 690), (522, 716), (506, 740), (494, 762), (476, 780),
              (466, 800), (450, 820), (420, 840), (394, 858), (374, 878), (362, 898),
              (362, 920), (366, 940), (358, 960), (350, 980), (344, 1000), (334, 1022),
              (338, 1048), (358, 1068), (394, 1066), (420, 1052), (430, 1030),
              (434, 1005), (442, 986), (456, 958), (466, 940), (482, 920), (500, 900),
              (514, 880), (534, 862), (542, 842), (554, 818), (554, 780), (562, 740),
              (570, 700)])
arm_R = poly([(742, 682), (772, 700), (792, 725), (804, 748), (816, 780), (830, 806),
              (842, 826), (860, 848), (878, 870), (896, 892), (904, 912), (906, 936),
              (900, 960), (908, 982), (922, 995), (936, 1018), (938, 1045), (925, 1062),
              (898, 1070), (876, 1060), (870, 1038), (870, 1012), (860, 990), (852, 978),
              (836, 960), (820, 940), (808, 920), (796, 900), (780, 878), (764, 860),
              (752, 838), (740, 814), (736, 780), (736, 750), (738, 715), (742, 690)])
layers.append(("arm_L", arm_L, True))
layers.append(("arm_R", arm_R & (~tail_like), True))

# 8 脸+脖子基底
face = poly([(482, 470), (500, 420), (560, 375), (735, 375), (800, 420), (818, 480),
             (812, 590), (770, 645), (700, 665), (600, 665), (530, 645), (488, 590)])
neck = poly([(585, 620), (710, 620), (710, 700), (585, 700)])
layers.append(("face_head", face | neck, True))

# 9/10 狐耳
ear_L = poly([(385, 88), (470, 80), (535, 140), (560, 200), (560, 292),
              (530, 300), (450, 300), (392, 295), (378, 200)])
ear_R = poly([(735, 200), (760, 140), (840, 80), (915, 88), (920, 200), (915, 295),
              (840, 300), (790, 300), (735, 292)])
layers.append(("ear_L", ear_L, True))
layers.append(("ear_R", ear_R, True))

# 11 前发刘海：只取额前中央刘海区（侧发与后发团留在 back_hair），发际线按颜色自动贴合
front_poly = poly([(430, 250), (480, 215), (560, 190), (720, 190), (800, 215),
                   (870, 250), (890, 340), (860, 430), (800, 470), (760, 470),
                   (640, 465), (540, 470), (480, 470), (430, 430), (415, 340)])
layers.append(("front_hair", front_poly & (~skin_like), True))

# 12/13 双麻花辫（含辫梢红结）
braid_L = poly([(345, 555), (515, 555), (505, 680), (500, 760), (475, 805),
                (390, 825), (330, 790), (335, 690), (365, 620)])
braid_R = poly([(765, 555), (905, 555), (960, 620), (985, 740), (980, 800),
                (920, 820), (840, 790), (805, 745), (800, 680), (775, 600)])
layers.append(("braid_L", braid_L, True))
layers.append(("braid_R", braid_R, True))

# 14/15 头顶两侧红蝴蝶结
ribbon_L = poly([(342, 282), (478, 282), (478, 410), (392, 425), (338, 405)])
ribbon_R = poly([(832, 282), (965, 282), (968, 405), (905, 425), (842, 412)])
layers.append(("ribbon_L", ribbon_L, True))
layers.append(("ribbon_R", ribbon_R, True))

# 16/17 眉毛（只取可见椭圆，避开刘海）
layers.append(("brow_L", ellipse(568, 445, 18, 13), True))
layers.append(("brow_R", ellipse(722, 444, 18, 13), True))

# 18/19 眼睛（含睫毛、眼白、虹膜、瞳孔、高光）
layers.append(("eye_L", ellipse(552, 530, 55, 52), True))
layers.append(("eye_R", ellipse(756, 529, 55, 52), True))

# 20 鼻子
layers.append(("nose", ellipse(648, 569, 13, 11), True))
# 21 嘴
layers.append(("mouth", ellipse(651, 593, 17, 11), True))

# 22/23 腮红（叠加层，不切分像素）
cheek_L = ellipse(552, 588, 48, 24)
cheek_R = ellipse(756, 588, 48, 24)

# ---------------- 像素归属切分 ----------------
remaining = opaque.copy()
assigned = {}
# 由前到后依次认领：最靠前的图层优先拿到像素
for name, mask, part in reversed(layers):
    claim = mask & remaining
    assigned[name] = claim
    remaining &= ~mask

leftover = int(remaining.sum())
print("leftover pixels:", leftover)
if leftover:
    ys, xs = np.where(remaining)
    print("  bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
    # 归给仍覆盖该像素的最靠前图层
    for name, mask, part in reversed(layers):
        hit = remaining & mask
        if hit.any():
            assigned[name] = assigned[name] | hit
            remaining &= ~hit
    print("  still unassigned:", int(remaining.sum()))
    if remaining.any():
        assigned["tail"] = assigned["tail"] | remaining

# ---------------- 脸部被五官挖掉的区域做扩散补肤色 ----------------
face_geo = face | neck
feat_all = (assigned["eye_L"] | assigned["eye_R"] | assigned["brow_L"] | assigned["brow_R"] |
            assigned["nose"] | assigned["mouth"]) & face_geo
valid = assigned["face_head"].copy()
rgb = arr[..., :3].astype(np.float32)
rgb_fill = rgb.copy()
for _ in range(200):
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
    rgb_fill[new] = (s[new] / c[new][:, None])
    valid = valid | new


def make_rgba(mask, inpaint_face=False):
    out = np.zeros((H, W, 4), np.uint8)
    out[..., :3][mask] = arr[..., :3][mask]
    out[..., 3][mask] = A[mask]
    if inpaint_face:
        # 五官占位处补肤色（只在脸部几何范围内、原本属于五官的像素）
        out[..., :3][feat_all] = np.clip(rgb_fill[feat_all], 0, 255).astype(np.uint8)
        out[..., 3][feat_all] = 255
    return Image.fromarray(out, "RGBA")


# ---------------- 导入 psd-tools 生成分层 PSD ----------------
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
os.makedirs(OUT_PARTS, exist_ok=True)

ordered_names = [n for n, _, _ in layers]  # 由后到前
print("layers:", len(ordered_names))

for name in ordered_names:
    img = make_rgba(assigned[name], inpaint_face=(name == "face_head"))
    bbox = img.getbbox()
    if bbox:
        crop = img.crop(bbox)
        PixelLayer.frompil(crop, psd, name=name, top=bbox[1], left=bbox[0])
        img.save(os.path.join(OUT_PARTS, name + ".png"))
        print(" ", name, "bbox", bbox)
    else:
        print(" ", name, "EMPTY!")

# 腮红叠加层：从原图复制对应椭圆区域，边缘羽化，叠在脸部之上（与底层像素相同，拼回不变）
for name, em in (("cheek_L", cheek_L), ("cheek_R", cheek_R)):
    img = img.copy() if False else None
    rgba = np.zeros((H, W, 4), np.uint8)
    soft = ndi.gaussian_filter(em.astype(np.float32), sigma=4)
    soft = np.clip((soft - 0.15) / 0.85, 0, 1)
    m = em & opaque
    rgba[..., :3][m] = arr[..., :3][m]
    rgba[..., 3][m] = (soft[m] * 255).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    bbox = out.getbbox()
    PixelLayer.frompil(out.crop(bbox), psd, name=name, top=bbox[1], left=bbox[0])
    out.save(os.path.join(OUT_PARTS, name + ".png"))
    print(" ", name, "bbox", bbox)

psd.save(OUT_PSD)
print("saved PSD:", OUT_PSD, os.path.getsize(OUT_PSD) // 1024, "KB")

# ---------------- 拼回校验 ----------------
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
print("recompose check: max rgb diff", int(diff.max()), "mean", round(float(diff.mean()), 4),
      "max alpha diff", int(diffa.max()))

# ---------------- 图层拼版自检图 ----------------
cols, cell = 6, 300
rows = (len(ordered_names) + 2 + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)), (245, 245, 245))
d = ImageDraw.Draw(sheet)
all_names = ordered_names + ["cheek_L", "cheek_R"]
for i, name in enumerate(all_names):
    p = os.path.join(OUT_PARTS, name + ".png")
    if not os.path.exists(p):
        continue
    img = Image.open(p).convert("RGBA")
    bb = img.getbbox()
    if bb:
        img = img.crop(bb)
    # 棋盘格背景
    bg = Image.new("RGBA", img.size, (235, 235, 235, 255))
    dd = ImageDraw.Draw(bg)
    s = 24
    for yy in range(0, img.height, s):
        for xx in range(0, img.width, s):
            if (xx // s + yy // s) % 2 == 0:
                dd.rectangle([xx, yy, xx + s - 1, yy + s - 1], fill=(210, 210, 210, 255))
    bg.alpha_composite(img)
    bg.thumbnail((cell - 8, cell - 8))
    x, y = (i % cols) * cell, (i // cols) * (cell + 22)
    sheet.paste(bg.convert("RGB"), (x + 4, y + 20))
    d.text((x + 6, y + 4), name, fill=(20, 20, 20))
sheet.save(OUT_SHEET)
print("saved sheet:", OUT_SHEET)