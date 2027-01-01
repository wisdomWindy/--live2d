# -*- coding: utf-8 -*-
"""Stage 1 of the 绵朵莉 split: watershed basin segmentation seeded by hand-placed markers.

Outputs work/seg/labels.npy (int16 layer index per pixel, -1 background) plus a preview.
Run:  python tools/art/seg_watershed.py
"""
import os, sys, json
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "work", "gen", "cand2_hq.png")
OUT = os.path.join(ROOT, "work", "seg")
os.makedirs(OUT, exist_ok=True)

# (layer name, list of seed strokes)  stroke = (x0,y0,x1,y1) drawn as a line of thickness 5
SEEDS = [
    # ---------------- back hair ----------------
    ("hair-back", [(690,102,700,100),(455,205,470,190),(378,300,372,320),(990,310,1000,318),
                   (560,700,566,760),(590,780,600,790),(820,690,830,750),(850,770,858,780),
                   (640,110,660,108),(1010,330,1005,345)]),
    # ---------------- ears + tufts ----------------
    ("ear-r", [(310,600,390,580)]),
    ("ear-l", [(1060,590,1000,570)]),
    ("ear-tuft-r", [(430,645,485,655)]),
    ("ear-tuft-l", [(892,640,945,660)]),
    # ---------------- face ----------------
    ("face", [(680,655,680,665),(610,610,625,625),(745,620,760,630),(680,470,690,465)]),
    # ---------------- eyes ----------------
    ("eyewhite-r", [(538,540,545,555),(560,495,590,490),(515,575,512,585),(575,612,595,612)]),
    ("iris-r", [(570,548,582,560),(583,585,590,592)]),
    ("eyewhite-l", [(828,545,835,550),(770,492,790,488),(850,572,855,580),(790,608,810,606)]),
    ("iris-l", [(780,550,795,555),(788,586,795,590)]),
    # ---------------- hair front ----------------
    ("hair-horn", [(585,230,592,235),(565,278,570,282)]),
    ("hair-bang-center", [(665,400,700,370),(640,430,660,420),(730,400,750,420)]),
    ("hair-bang-r", [(540,415,555,400),(505,455,515,445)]),
    ("hair-bang-l", [(815,415,835,430),(800,455,810,445)]),
    ("hair-side-r", [(390,430,410,440),(480,450,495,462),(420,480,435,485)]),
    ("hair-side-l", [(935,450,950,455),(985,395,992,400),(900,470,910,475)]),
    # ---------------- headband + bow ----------------
    ("headband", [(545,255,555,248),(600,215,610,208),(665,180,675,176),(735,165,745,165)]),
    ("bow-wing-r", [(815,120,825,130),(865,180,875,190),(830,60,845,75)]),
    ("bow-wing-l", [(980,235,995,245),(1030,255,1042,265)]),
    ("bow-knot", [(900,220,905,225)]),
    ("bow-tail", [(912,280,918,286),(930,298,936,302)]),
    # ---------------- neck / collar / bell ----------------
    ("collar-r", [(545,770,560,780),(620,790,632,795),(590,745,600,750)]),
    ("collar-l", [(795,760,810,768),(830,782,842,788)]),
    ("neck-ribbon", [(685,735,690,745),(665,715,675,712),(700,712,708,715)]),
    ("bell", [(660,825,675,830),(710,825,718,822),(688,768,690,772)]),
    ("bell-pom-r", [(625,915,645,905)]),
    ("bell-pom-l", [(730,915,745,930)]),
    ("neck", [(618,712,625,720),(728,715,735,722)]),
    # ---------------- dress / belt / pouch ----------------
    ("dress", [(575,865,585,875),(795,870,805,860),(618,1005,630,1010),(700,1010,715,1005),
               (560,1090,575,1085),(620,850,640,860),(660,940,670,930),(720,1000,740,1020)]),
    ("dress-lace", [(520,1150,540,1150),(690,1130,710,1130),(800,1170,815,1170)]),
    ("petticoat", [(570,1275,590,1270),(720,1260,740,1260),(450,1258,462,1258)]),
    ("apron-belt", [(570,962,590,960),(765,950,790,948),(820,945,830,945),(680,966,690,968)]),
    ("pouch", [(808,1125,822,1130),(938,1145,948,1150),(800,1170,815,1175),(930,1100,940,1105)]),
    ("pouch-bow", [(872,1205,878,1215),(910,1195,915,1200)]),
    # ---------------- arms ----------------
    ("arm-r", [(430,920,450,930),(395,965,408,972),(480,885,492,892),(360,1032,372,1038),(290,1060,305,1068)]),
    ("arm-l", [(920,920,940,930),(975,965,988,972),(870,885,882,892),(1045,1030,1056,1036),(1105,1060,1118,1066)]),
    # ---------------- legs / shoes ----------------
    ("leg-r", [(560,1340,572,1345),(565,1420,580,1425),(575,1470,588,1475)]),
    ("leg-l", [(770,1340,780,1345),(765,1420,780,1425),(790,1470,802,1475)]),
    ("shoe-r", [(540,1605,555,1610),(620,1585,632,1590),(575,1662,590,1665),(500,1538,505,1543),(570,1515,585,1512)]),
    ("shoe-l", [(765,1605,780,1610),(835,1585,848,1590),(790,1662,805,1665),(856,1543,860,1548),(790,1512,805,1510)]),
]

NAMES = [s[0] for s in SEEDS]


def background_mask(im):
    mn = im.min(2).astype(int); mx = im.max(2).astype(int)
    white = ((mn >= 248) & ((mx - mn) <= 10)).astype(np.uint8)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(white, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    return np.isin(lab, list(border))


def main():
    im = np.array(Image.open(SRC).convert("RGB"))
    H, W = im.shape[:2]
    bg = background_mask(im)
    fg = ~bg

    # ---- ridge / edge map ----
    mn = im.min(2).astype(np.float32)
    gray = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    gmag = np.sqrt(gx * gx + gy * gy)
    # colour gradient too (blue<->pink borders without a dark line)
    gm3 = np.sqrt(sum(cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)[..., c] ** 2 +
                      cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)[..., c] ** 2 for c in range(3)))
    strong = (gmag > 55) | (gm3 > 95) | (mn < 185)
    wall = cv2.dilate(strong.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    edge = np.where(wall > 0, 255.0, np.clip(gmag * 0.6, 0, 120))
    edge = np.clip(edge, 0, 255).astype(np.uint8)
    # bg is a wall
    edge[bg] = 255

    # ---- markers ----
    markers = np.zeros((H, W), np.int32)
    for i, (name, strokes) in enumerate(SEEDS, start=1):
        for (x0, y0, x1, y1) in strokes:
            cv2.line(markers, (x0, y0), (x1, y1), int(i), thickness=5)
    markers[bg] = -1
    # any marker accidentally on bg -> revert to 0
    for i in range(1, len(SEEDS) + 1):
        pass
    markers[(markers > 0) & bg] = 0

    cv2.setRNGSeed(7)
    ws = cv2.watershed(cv2.cvtColor(edge, cv2.COLOR_GRAY2BGR), markers.copy())
    labels = ws.copy()
    # watershed boundary pixels = -1 -> assign nearest labelled pixel
    from scipy import ndimage as ndi
    valid = labels > 0
    if (labels == -1).any() or (labels == 0).any():
        idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
        lab2 = labels.copy()
        fill = (labels <= 0)
        lab2[fill] = labels[idx[0][fill], idx[1][fill]]
        labels = lab2
    labels[bg] = 0
    np.save(os.path.join(OUT, "labels.npy"), labels.astype(np.int16))
    with open(os.path.join(OUT, "names.json"), "w", encoding="utf-8") as f:
        json.dump(NAMES, f, ensure_ascii=False, indent=1)

    # ---- preview ----
    rng = np.random.RandomState(11)
    pal = rng.randint(40, 255, (len(SEEDS) + 1, 3)).astype(np.uint8); pal[0] = 255
    vis = pal[labels]
    # overlay original outlines faintly
    out = Image.fromarray(vis)
    os.makedirs(os.path.join(OUT), exist_ok=True)
    out.save(os.path.join(OUT, "ws_preview.png"))
    out.resize((W // 2, H // 2), Image.NEAREST).save(os.path.join(OUT, "ws_preview_half.png"))

    # stats
    for i, name in enumerate(NAMES, start=1):
        m = labels == i
        ys, xs = np.where(m)
        print(f"{i:3d} {name:18s} area={m.sum():7d} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")


if __name__ == "__main__":
    main()
