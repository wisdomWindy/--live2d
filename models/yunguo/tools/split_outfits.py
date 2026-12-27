# -*- coding: utf-8 -*-
"""
云果 4 套换装设定图 → Live2D 分层 PSD（每套 ≤30 部件，满足 Cubism FREE 上限）
输入: tools/outfit_work/0X/base.png (1373x1717 RGBA 透明底，由 prep_outfits.py 生成)
输出: model/outfits/outfit0X/yunguo_0X_layers.psd + parts/*.png
      tools/outfit_work/0X/sheet.png (自检拼版，临时目录，可按需重新生成)

切分思路与原 yunguo_layers.psd 一致：由后到前定义多边形/椭圆区域，前景层优先认领不透明像素；
支持颜色过滤（and_c / not_c）；五官从 face_head 挖出后做邻域扩散补肤色；
face_head 中残留的强橙色发丝按位置回迁给 front_hair / back_hair。
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tools", "outfit_work")
OUT_ROOT = os.path.join(ROOT, "model", "outfits")


def poly_mask(points, W, H):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return np.array(m) > 0


class Ctx:
    def __init__(self, tag, gap=None):
        self.tag = tag
        self.dir = os.path.join(WORK, tag)
        self.im = Image.open(os.path.join(self.dir, "base.png")).convert("RGBA")
        self.W, self.H = self.im.size
        a = np.array(self.im)
        if gap:
            gm = poly_mask(gap, self.W, self.H) & (a[..., 3] > 0)
            a[gm] = 0
        self.arr = a
        self.R, self.G, self.B, self.A = [a[..., i].astype(int) for i in range(4)]
        self.opaque = self.A > 0
        self.yy, self.xx = np.ogrid[:self.H, :self.W]
        R, G, B = self.R, self.G, self.B
        hsv = np.array(Image.fromarray(a[..., :3], "RGB").convert("HSV"))
        Hh, Ss, Vv = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
        self.C = {
            # 皮肤/暖白（含高光头发会偏粉：G<180 不算皮肤）
            "skin_broad": (R > 222) & (G > 180) & (B > 150),
            # 强橙色头发/尾巴
            "hair_strong": (R - B > 90) & (G < 175) & (R > 140),
            # 红（HSV 色相 ≤ 11°，排除橙发；含暗红丝带）
            "red_hue": ((Hh <= 8) | (Hh >= 246)) & (Ss >= 110) & (Vv >= 60),
            # 绿（竹叶/披肩竹青/苔绿，要求 G>=R 以免误伤奶白手套）
            "green": (G >= R) & (G - B > 15) & (G > 80),
            # 橙（尾巴/棕毛）
            "orange": (R - B > 70) & (R - G > 25) & (G < 200) & (R > 150),
            # 棕（松果木色，排除橙发与红丝带）
            "brown": (R > 80) & (R < 228) & (R - G > 15) & (R - G < 95) & (G - B >= 12) & (B < 160) & (G < 190),
            # 青（04 靛青披肩/袖口）
            "teal": (B >= R + 8) & (G >= R) & (R < 120) & (B > 55),
        }

    def poly(self, pts):
        return poly_mask(pts, self.W, self.H)

    def ell(self, cx, cy, rx, ry):
        return ((self.xx - cx) / rx) ** 2 + ((self.yy - cy) / ry) ** 2 <= 1.0

    def rect(self, x0, y0, x1, y1):
        m = np.zeros((self.H, self.W), bool)
        m[y0:y1, x0:x1] = True
        return m


# ---------------------------------------------------------------- 通用构图部件
def feature_specs(fx, face_pts, neck_pts, cheeks):
    spec = {
        "face_head": [("p", face_pts)] + ([("p", neck_pts)] if neck_pts else []),
        "brow_L": [("e", *fx["brow_L"])],
        "brow_R": [("e", *fx["brow_R"])],
        "eye_L": [("e", *fx["eye_L"])],
        "eye_R": [("e", *fx["eye_R"])],
        "nose": [("e", *fx["nose"])],
        "mouth": [("e", *fx["mouth"])],
    }
    return spec, cheeks


def head_common(earL, earR, fringe_pts, braidL, braidR, ribL, ribR, face_pts, neck_pts, fx, cheeks,
                braid_filter=True, rib_filter=True):
    spec = {
        "ear_L": [("p", earL)],
        "ear_R": [("p", earR)],
        "front_hair": [("p", fringe_pts), ("not_c", "skin_broad")],
        "braid_L": [("p", braidL)] + ([("not_c", "green"), ("not_c", "teal")] if braid_filter else []),
        "braid_R": [("p", braidR)] + ([("not_c", "green"), ("not_c", "teal")] if braid_filter else []),
        "ribbon_L": [("p", ribL)] + ([("and_c", "red_hue")] if rib_filter else []),
        "ribbon_R": [("p", ribR)] + ([("and_c", "red_hue")] if rib_filter else []),
    }
    fs, ck = feature_specs(fx, face_pts, neck_pts, cheeks)
    spec.update(fs)
    return spec, ck


# 各套共用的脸部轮廓 / 五官（按 1373x1717 画布）
FACE_PTS = [(510, 540), (516, 494), (548, 462), (596, 450), (705, 450), (738, 458),
            (754, 480), (766, 504), (780, 522), (794, 542), (794, 580), (776, 612), (728, 642),
            (640, 646), (566, 634), (524, 606)]
FRINGE = [(418, 262), (900, 262), (912, 380), (880, 452), (818, 478), (590, 478),
          (468, 452), (418, 380)]
EAR_L = [(405, 275), (410, 200), (428, 150), (458, 108), (490, 92), (520, 108), (538, 152),
         (546, 212), (546, 292), (480, 288), (430, 288)]
EAR_R = [(772, 292), (772, 212), (788, 152), (818, 110), (856, 92), (888, 108), (908, 160),
         (912, 222), (906, 288), (850, 292)]
FX = {"brow_L": (572, 445, 24, 11), "brow_R": (759, 445, 24, 11),
      "eye_L": (558, 535, 60, 56), "eye_R": (753, 535, 54, 56),
      "nose": (655, 559, 9, 9), "mouth": (655, 580, 14, 9)}
# 红蝴蝶结：多边形给足范围（含飘带），由 red_hue 滤掉橙发
RIB_L = [(340, 282), (492, 280), (496, 410), (470, 440), (420, 444), (380, 440), (346, 430), (322, 360)]
RIB_R = [(814, 285), (964, 282), (972, 405), (948, 438), (900, 442), (852, 436), (818, 410), (808, 345)]


# ================================================================ 01 竹露园丁
def def_01():
    c = Ctx("01")
    P = {}
    P["hat_straw"] = [("p", [(850, 600), (1010, 590), (1105, 700), (1110, 800), (1075, 900),
                             (1010, 990), (920, 1015), (840, 1000), (830, 800)])]
    P["back_hair"] = [("p", [(310, 150), (1030, 150), (1030, 560), (995, 690), (930, 800),
                             (870, 860), (760, 860), (600, 850), (430, 850), (330, 800), (300, 620)])]
    P["tail"] = [("p", [(720, 1180), (760, 1050), (860, 960), (1000, 925), (1150, 925),
                        (1255, 1000), (1265, 1150), (1210, 1270), (1080, 1330), (900, 1335),
                        (790, 1305), (730, 1240)])]
    P["leg_L"] = [("r", 505, 1140, 663, 1665)]
    P["leg_R"] = [("p", [(663, 1150), (772, 1150), (778, 1300), (800, 1360), (800, 1665), (663, 1665)])]
    P["overalls"] = [("p", [(550, 630), (770, 630), (785, 700), (805, 760), (848, 825),
                            (855, 960), (848, 1090), (828, 1186), (445, 1188), (442, 1100),
                            (468, 960), (500, 860), (520, 780), (545, 700)])]
    P["cape"] = [("p", [(555, 625), (765, 625), (828, 652), (872, 712), (880, 760), (876, 800),
                        (858, 818), (820, 812), (780, 800), (735, 790), (650, 782), (560, 790),
                        (510, 820), (466, 822), (440, 808), (432, 780), (452, 715), (505, 668)])]
    P["arm_L"] = [("p", [(494, 826), (466, 842), (436, 862), (412, 888), (392, 916), (386, 946),
                         (392, 978), (398, 1000), (340, 1004), (331, 1030), (340, 1052), (366, 1066),
                         (400, 1068), (436, 1058), (458, 1036), (466, 1010), (480, 990), (505, 970),
                         (530, 950), (548, 925), (548, 890), (530, 850)]), ("not_c", "green")]
    P["arm_R"] = [("p", [(804, 838), (840, 840), (864, 868), (886, 904), (898, 940), (904, 972),
                         (922, 990), (948, 1002), (962, 1026), (956, 1050), (932, 1066), (900, 1062),
                         (870, 1040), (860, 1016), (852, 994), (838, 976), (816, 958), (792, 940),
                         (774, 916), (760, 890), (768, 856)]), ("not_c", "green")]
    P["toolbag"] = [("p", [(755, 878), (795, 878), (806, 928), (822, 940), (846, 962), (860, 1002),
                           (854, 1050), (826, 1082), (780, 1092), (724, 1084), (704, 1040),
                           (710, 992), (732, 966), (744, 944), (748, 905)]), ("not_c", "green")]

    hd, E = head_common(
        earL=EAR_L, earR=EAR_R, fringe_pts=FRINGE,
        braidL=[(400, 570), (480, 570), (505, 590), (512, 635), (502, 678), (475, 700), (465, 720),
                (475, 765), (455, 795), (415, 803), (375, 792), (352, 755), (362, 725), (388, 708),
                (402, 685), (398, 640), (396, 600)],
        braidR=[(770, 540), (900, 540), (930, 566), (930, 596), (912, 610), (902, 626), (892, 648),
                (890, 660), (904, 684), (928, 700), (926, 730), (956, 728), (960, 744), (944, 760),
                (920, 772), (900, 784), (886, 782), (884, 748), (870, 734), (846, 732),
                (832, 716), (832, 706), (844, 692), (822, 694), (800, 686), (792, 664), (790, 644),
                (794, 624), (784, 610), (770, 602)],
        ribL=[(376, 328), (384, 318), (400, 316), (418, 326), (432, 312), (448, 303), (460, 300),
              (463, 330), (446, 350), (437, 360), (424, 366), (431, 382), (434, 400), (424, 407),
              (412, 403), (408, 385), (404, 374), (398, 380), (386, 394), (380, 397), (366, 407),
              (362, 398), (378, 382), (396, 372), (406, 360), (390, 368), (378, 358), (374, 342)],
        ribR=[(838, 310), (860, 302), (882, 318), (900, 312), (935, 308), (940, 340), (932, 352),
              (910, 360), (943, 372), (950, 385), (925, 395), (900, 378), (894, 392), (878, 396),
              (872, 360), (858, 352), (842, 340)],
        face_pts=FACE_PTS,
        neck_pts=[(612, 600), (730, 600), (735, 660), (605, 660)],
        fx=FX,
        cheeks=((548, 600, 34, 20), (762, 600, 34, 20)))
    P.update(hd)
    P["leaf_clip"] = [("p", [(782, 392), (808, 360), (840, 348), (868, 360), (882, 394), (862, 440),
                             (822, 452), (794, 430)]), ("and_c", "green")]

    order = ["hat_straw", "back_hair", "tail", "leg_L", "leg_R", "overalls", "cape", "arm_L", "arm_R",
             "toolbag", "face_head", "ear_L", "ear_R", "front_hair", "braid_L", "braid_R",
             "ribbon_L", "ribbon_R", "leaf_clip", "brow_L", "brow_R", "eye_L", "eye_R", "nose", "mouth"]
    return c, P, order, E


# ================================================================ 02 苹果祭
def def_02():
    gap = [(626, 1165), (662, 1165), (674, 1300), (688, 1445), (656, 1445), (640, 1340), (622, 1220)]
    c = Ctx("02", gap=gap)
    P = {}
    P["back_hair"] = [("p", [(325, 120), (1010, 120), (1010, 560), (995, 690), (940, 765), (870, 800),
                             (560, 800), (430, 765), (340, 700), (308, 560)])]
    P["tail"] = [("p", [(760, 1240), (785, 1080), (850, 1000), (975, 930), (1120, 930), (1210, 1010),
                        (1240, 1110), (1215, 1235), (1120, 1305), (980, 1345), (860, 1335), (780, 1285)])]
    P["leg_L"] = [("r", 500, 1110, 663, 1665)]
    P["leg_R"] = [("p", [(663, 1110), (775, 1110), (780, 1240), (800, 1300), (800, 1665), (663, 1665)])]
    P["dress"] = [("p", [(585, 635), (755, 635), (792, 720), (792, 880), (860, 1010), (875, 1085),
                         (845, 1145), (760, 1160), (650, 1160), (540, 1155), (430, 1140), (398, 1090),
                         (430, 1010), (508, 900), (518, 760), (540, 700)])]
    P["haori_L"] = [("p", [(575, 688), (480, 718), (408, 765), (350, 835), (300, 910), (290, 948),
                           (312, 1005), (332, 1075), (350, 1140), (372, 1200), (400, 1248), (440, 1264),
                           (480, 1246), (512, 1212), (530, 1172), (522, 1148), (470, 1148), (436, 1138),
                           (432, 1040), (450, 1002), (485, 1005), (612, 965), (614, 900), (595, 860),
                           (565, 815), (545, 770), (555, 720)])]
    P["haori_R"] = [("p", [(770, 678), (840, 680), (905, 700), (962, 726), (990, 760), (984, 800),
                           (964, 830), (962, 870), (966, 930), (976, 990), (970, 1060), (960, 1120),
                           (952, 1180), (952, 1220), (940, 1262), (900, 1272), (862, 1262), (840, 1230),
                           (838, 1190), (870, 1150), (880, 1100), (872, 1040), (862, 1000), (850, 960),
                           (830, 920), (800, 890), (780, 860), (766, 820), (762, 750)])]
    P["hand_L"] = [("p", [(298, 922), (332, 912), (362, 934), (365, 966), (352, 992), (320, 1002),
                          (292, 986), (282, 954)])]
    P["candy_bag"] = [("p", [(980, 762), (1034, 762), (1064, 790), (1114, 930), (1114, 976), (1062, 1008),
                             (978, 1003), (928, 952), (940, 900), (946, 860), (972, 792)])]
    P["hand_R"] = [("p", [(982, 690), (1022, 682), (1048, 700), (1042, 742), (1016, 774), (980, 778),
                          (958, 752), (948, 720), (964, 700)])]
    P["obi"] = [("p", [(552, 788), (772, 788), (778, 840), (766, 896), (650, 896), (620, 870),
                       (558, 892), (546, 840)])]
    P["bell_cord"] = [("p", [(640, 856), (660, 862), (668, 890), (680, 902), (698, 912), (706, 935),
                              (708, 965), (696, 992), (668, 1004), (646, 996), (636, 968), (640, 940),
                              (648, 920), (650, 896), (638, 878)])]
    P["fox_mask"] = [("p", [(735, 842), (800, 842), (842, 880), (848, 950), (818, 1008), (760, 1014),
                            (712, 982), (706, 910), (716, 870)])]

    hd, E = head_common(
        earL=EAR_L, earR=EAR_R, fringe_pts=FRINGE,
        braidL=[(368, 556), (512, 556), (512, 652), (502, 730), (472, 784), (412, 795), (358, 762),
                (346, 682), (356, 600)],
        braidR=[(776, 556), (898, 556), (922, 592), (936, 646), (936, 700), (922, 735), (892, 745),
                (862, 735), (838, 708), (808, 688), (778, 668), (760, 620), (764, 580)],
        ribL=RIB_L, ribR=RIB_R,
        face_pts=FACE_PTS,
        neck_pts=[(606, 600), (728, 600), (732, 672), (602, 672)],
        fx=FX,
        cheeks=())
    hd["ribbon_R"] = None  # 02 右侧是苹果发饰，无红蝴蝶结
    hd["ribbon_L"] = None  # 02 左侧无发结
    P.update(hd)
    P["apple_clip"] = [("p", [(780, 330), (800, 305), (836, 300), (838, 282), (850, 276), (858, 295),
                              (880, 278), (908, 275), (905, 305), (885, 320), (905, 350), (908, 395),
                              (890, 425), (850, 435), (805, 425), (785, 395), (778, 360)])]

    order = ["back_hair", "tail", "leg_L", "leg_R", "dress", "haori_L", "haori_R", "hand_L", "candy_bag",
             "hand_R", "obi", "bell_cord", "fox_mask", "face_head", "ear_L", "ear_R", "front_hair",
             "braid_L", "braid_R", "apple_clip", "brow_L", "brow_R",
             "eye_L", "eye_R", "nose", "mouth"]
    return c, P, order, E


# ================================================================ 03 炉边暖冬
def def_03():
    c = Ctx("03")
    P = {}
    P["back_hair"] = [("p", [(320, 140), (990, 140), (990, 560), (960, 660), (900, 725), (760, 745),
                             (560, 745), (430, 725), (342, 660), (310, 560)])]
    P["tail"] = [("p", [(760, 1200), (780, 1050), (850, 945), (980, 880), (1120, 880), (1205, 960),
                        (1225, 1080), (1195, 1220), (1100, 1305), (950, 1335), (830, 1305), (760, 1260)])]
    P["leg_L"] = [("r", 495, 1140, 656, 1645)]
    P["leg_R"] = [("p", [(655, 1140), (770, 1140), (782, 1230), (800, 1300), (800, 1645), (655, 1645)])]
    P["dress_knit"] = [("p", [(560, 600), (730, 600), (792, 680), (822, 780), (872, 880), (922, 1060),
                              (924, 1140), (900, 1152), (880, 1186), (780, 1200), (660, 1202),
                              (540, 1198), (430, 1190), (392, 1160), (398, 1060), (450, 900),
                              (500, 780), (528, 680)])]
    P["basket"] = [("p", [(282, 1002), (330, 998), (360, 1040), (385, 1080), (410, 1110), (440, 1150),
                          (466, 1180), (470, 1210), (462, 1262), (420, 1290), (330, 1296), (240, 1284),
                          (200, 1230), (196, 1150), (230, 1100), (268, 1060)])]
    P["arm_L"] = [("p", [(460, 865), (420, 888), (388, 920), (360, 960), (330, 990), (308, 998),
                         (290, 995), (280, 1015), (286, 1042), (306, 1060), (342, 1068), (386, 1060),
                         (425, 1035), (455, 1000), (480, 960), (488, 915), (480, 880)])]
    P["arm_R"] = [("p", [(818, 878), (868, 900), (910, 940), (950, 980), (990, 1000), (1022, 1008),
                         (1030, 1030), (1020, 1048), (990, 1056), (940, 1050), (884, 1026), (842, 986),
                         (808, 932), (798, 900)])]
    P["cape"] = [("p", [(478, 618), (792, 618), (862, 658), (942, 718), (992, 780), (998, 850),
                        (962, 892), (902, 902), (862, 872), (842, 902), (762, 932), (702, 902),
                        (662, 882), (612, 902), (562, 936), (522, 902), (430, 902), (380, 882),
                        (352, 842), (378, 760), (428, 690)])]
    P["scarf"] = [("p", [(488, 610), (558, 582), (700, 578), (782, 598), (822, 640), (792, 702),
                         (722, 722), (650, 702), (600, 722), (528, 702), (492, 660)])]

    hd, E = head_common(
        earL=EAR_L, earR=EAR_R, fringe_pts=FRINGE,
        braidL=[(342, 560), (400, 560), (422, 580), (428, 620), (420, 650), (426, 664), (418, 698),
                (410, 724), (404, 754), (386, 770), (352, 768), (326, 744), (324, 718), (342, 700),
                (354, 680), (352, 640), (346, 600)],
        braidR=[(848, 556), (915, 552), (940, 580), (950, 620), (950, 655), (956, 668), (948, 700),
                (940, 726), (932, 750), (914, 758), (892, 750), (886, 730), (878, 720), (872, 695),
                (860, 676), (850, 648), (848, 600)],
        ribL=[(372, 285), (492, 283), (496, 400), (482, 432), (448, 438), (404, 434), (376, 424),
              (360, 350)],
        ribR=[(802, 286), (920, 286), (930, 396), (920, 432), (890, 438), (848, 434), (820, 424),
              (800, 350)],
        face_pts=FACE_PTS, neck_pts=None, fx=FX, cheeks=())
    P.update(hd)
    P["pinecone_L"] = [("p", [(384, 368), (400, 362), (424, 350), (440, 354), (442, 372), (438, 392),
                              (430, 412), (412, 422), (398, 426), (382, 432), (376, 420), (390, 408),
                              (384, 394), (382, 380)])]
    P["pinecone_R"] = [("p", [(916, 368), (900, 362), (876, 350), (860, 354), (858, 372), (862, 392),
                              (870, 412), (888, 422), (902, 426), (918, 432), (924, 420), (910, 408),
                              (916, 394), (918, 380)])]
    P["earpom_L"] = [("e", 437, 612, 34, 34)]
    P["earpom_R"] = [("e", 867, 601, 34, 36)]

    order = ["back_hair", "tail", "leg_L", "leg_R", "dress_knit", "basket", "arm_L", "arm_R", "cape",
             "scarf", "face_head", "ear_L", "ear_R", "front_hair", "braid_L", "braid_R",
             "pinecone_L", "pinecone_R", "earpom_L", "earpom_R", "ribbon_L", "ribbon_R",
             "brow_L", "brow_R", "eye_L", "eye_R", "nose", "mouth"]
    return c, P, order, E


# ================================================================ 04 星露夜话
def def_04():
    c = Ctx("04")
    P = {}
    P["back_hair"] = [("p", [(320, 140), (975, 140), (975, 560), (945, 660), (900, 725), (760, 745),
                             (560, 745), (430, 725), (345, 660), (310, 560)])]
    P["tail"] = [("p", [(765, 1180), (795, 1000), (875, 860), (898, 720), (940, 620), (1030, 590),
                        (1160, 618), (1252, 700), (1292, 800), (1272, 980), (1222, 1150), (1122, 1262),
                        (980, 1302), (860, 1282), (788, 1242)])]
    P["tail_ring"] = [("p", [(915, 860), (960, 862), (1020, 875), (1080, 878), (1115, 870), (1150, 856),
                             (1185, 856), (1195, 890), (1215, 940), (1225, 1000), (1228, 1060), (1226, 1120),
                             (1228, 1180), (1230, 1230), (1222, 1252), (1205, 1258), (1178, 1250),
                             (1182, 1200), (1186, 1140), (1180, 1090), (1170, 1040), (1165, 990),
                             (1160, 940), (1150, 900), (1140, 890), (1118, 905), (1130, 940), (1128, 965),
                             (1115, 975), (1100, 955), (1108, 925), (1100, 910), (1050, 915), (990, 912),
                             (950, 900), (925, 895), (912, 875)])]
    P["leg_L"] = [("r", 500, 1120, 656, 1665)]
    P["leg_R"] = [("p", [(655, 1120), (780, 1120), (790, 1220), (810, 1290), (810, 1665), (655, 1665)])]
    P["dress"] = [("p", [(580, 620), (748, 620), (784, 700), (792, 800), (842, 900), (862, 980),
                         (876, 1040), (878, 1108), (862, 1128), (800, 1156), (720, 1170), (640, 1172),
                         (560, 1166), (470, 1138), (414, 1106), (392, 1080), (398, 1040), (448, 900),
                         (518, 800), (540, 700)])]
    P["sleeve_L"] = [("p", [(470, 790), (400, 782), (330, 790), (275, 810), (248, 850), (240, 900),
                            (252, 950), (285, 985), (300, 1000), (308, 1030), (340, 1045), (360, 1055),
                            (372, 1065), (380, 1120), (405, 1180), (440, 1235), (480, 1272), (508, 1258),
                            (502, 1200), (475, 1165), (430, 1110), (400, 1055), (396, 1010), (420, 975),
                            (455, 935), (480, 890), (478, 840)])]
    P["sleeve_R"] = [("p", [(715, 812), (780, 806), (836, 819), (877, 851), (891, 878), (882, 924),
                            (918, 933), (955, 955), (972, 984), (962, 1024), (938, 1058), (922, 1106),
                            (902, 1152), (884, 1196), (864, 1222), (838, 1215), (820, 1186), (812, 1150),
                            (800, 1124), (809, 1060), (791, 1015), (764, 960), (745, 905), (723, 860),
                            (709, 824)])]
    P["robe_cape"] = [("p", [(545, 636), (470, 658), (408, 700), (392, 750), (330, 748), (250, 758),
                             (215, 778), (228, 800), (300, 802), (390, 828), (500, 832), (566, 806),
                             (578, 730), (562, 680)]),
                      ("p", [(760, 636), (832, 658), (892, 710), (896, 770), (872, 822), (800, 842),
                             (735, 824), (698, 730), (720, 680)])]
    P["obi"] = [("p", [(528, 752), (792, 752), (800, 798), (792, 840), (772, 870), (758, 872),
                       (748, 900), (760, 916), (770, 930), (760, 945), (744, 952), (750, 980),
                       (768, 972), (788, 976), (796, 1000), (778, 1012), (766, 1012), (762, 1040),
                       (794, 1048), (796, 1094), (750, 1098), (742, 1060), (750, 1030), (740, 1004),
                       (744, 980), (734, 952), (740, 926), (728, 900), (712, 862), (700, 862),
                       (692, 900), (690, 948), (652, 946), (650, 860), (628, 838),
                       (600, 850), (556, 858), (530, 850), (520, 800)])]
    P["lantern"] = [("p", [(240, 1065), (250, 1040), (280, 1032), (310, 1032), (332, 1045), (345, 1080),
                           (362, 1095), (384, 1110), (394, 1150), (394, 1220), (384, 1300), (354, 1342),
                           (348, 1402), (334, 1482), (294, 1482), (288, 1402), (268, 1342), (228, 1300),
                           (212, 1180), (228, 1120), (238, 1095)])]
    P["hand_L"] = [("p", [(286, 980), (310, 962), (340, 956), (356, 970), (358, 996), (348, 1022),
                          (330, 1040), (306, 1036), (288, 1018), (280, 996)])]
    P["hand_R"] = [("p", [(900, 984), (922, 974), (946, 976), (962, 994), (958, 1022), (940, 1042),
                          (916, 1044), (898, 1028), (892, 1004)])]

    hd, E = head_common(
        earL=EAR_L, earR=EAR_R, fringe_pts=FRINGE,
        braidL=[(368, 556), (505, 556), (508, 640), (496, 700), (478, 745), (455, 775), (430, 792),
                (398, 788), (370, 758), (350, 715), (355, 650), (360, 600)],
        braidR=[(782, 556), (905, 556), (925, 610), (930, 680), (918, 720), (892, 742), (860, 740),
                (840, 705), (815, 690), (785, 650), (760, 610), (765, 580)],
        ribL=[(370, 292), (468, 288), (474, 380), (462, 406), (440, 412), (400, 408), (376, 400),
              (362, 350)],
        ribR=[(818, 294), (912, 290), (922, 380), (912, 408), (890, 414), (850, 410), (822, 400),
              (810, 350)],
        face_pts=FACE_PTS,
        neck_pts=[(600, 600), (722, 600), (724, 640), (598, 640)],
        fx=FX, cheeks=())
    P.update(hd)
    P["moon_hairpin"] = [("p", [(728, 290), (776, 294), (792, 330), (832, 344), (842, 400), (822, 456),
                                (774, 456), (768, 400), (738, 380), (718, 340)])]

    order = ["back_hair", "tail", "tail_ring", "leg_L", "leg_R", "dress", "sleeve_L", "sleeve_R",
             "robe_cape", "obi", "lantern", "hand_L", "hand_R", "face_head", "ear_L", "ear_R",
             "front_hair", "braid_L", "braid_R", "ribbon_L", "ribbon_R", "moon_hairpin", "brow_L",
             "brow_R", "eye_L", "eye_R", "nose", "mouth"]
    return c, P, order, E


# ================================================================ 通用切分 + PSD 生成
def split_one(tag, builder):
    c, P, order, E = builder()
    W, H, arr, A, opaque = c.W, c.H, c.arr, c.A, c.opaque

    def mk_mask(spec):
        m = np.zeros((H, W), bool)
        if not spec:
            return m
        for item in spec:
            if isinstance(item, tuple) and item[0] == "p":
                m |= c.poly(item[1])
            elif isinstance(item, tuple) and item[0] == "e":
                m |= c.ell(*item[1:])
            elif isinstance(item, tuple) and item[0] == "r":
                m |= c.rect(*item[1:])
            elif isinstance(item, tuple) and item[0] == "and_c":
                m &= c.C[item[1]]
            elif isinstance(item, tuple) and item[0] == "not_c":
                m &= ~c.C[item[1]]
        return m

    masks = {n: mk_mask(P[n]) for n in order}

    remaining = opaque.copy()
    assigned = {}
    for name in reversed(order):  # 前景优先
        claim = masks[name] & remaining
        assigned[name] = claim
        remaining &= ~masks[name]

    leftover = int(remaining.sum())
    print(f"[{tag}] layers={len(order)} (+{len(E)} cheeks = {len(order)+len(E)} parts) leftover={leftover}")
    if leftover:
        ys, xs = np.where(remaining)
        print("   leftover bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max())
        # 兜底归属：把遗留像素（未被任何多边形覆盖的描边/边缘）交给最近的已认领图层
        lab = np.full((H, W), -1, np.int32)
        for i, name in enumerate(order):
            lab[assigned[name]] = i
        if (lab >= 0).any():
            ind = ndi.distance_transform_edt(lab < 0, return_distances=False, return_indices=True)
            nearest = lab[ind[0], ind[1]]
            for i, name in enumerate(order):
                assigned[name] |= remaining & (nearest == i)
        remaining[:] = False

    # 五官挖空补肤色
    face_geo = masks["face_head"]
    feat_all = (assigned["eye_L"] | assigned["eye_R"] | assigned["brow_L"] | assigned["brow_R"] |
                assigned["nose"] | assigned["mouth"]) & face_geo
    # face_head 内残留的非皮肤像素（发丝/描边）→ 回迁给 front_hair（刘海多边形内）或 back_hair
    skin_core = ((c.R > 215) & (c.G > 165) & (c.B > 130) & (c.R - c.B < 110) & (c.R - c.G < 75))
    hair_in_face = assigned["face_head"] & ~skin_core & ~feat_all
    fringe_m = c.poly(FRINGE)
    move_front = hair_in_face & fringe_m
    move_back = hair_in_face & ~fringe_m
    assigned["face_head"] &= ~(move_front | move_back)
    assigned["front_hair"] |= move_front
    assigned["back_hair"] |= move_back
    if move_front.any() or move_back.any():
        print(f"   hair re-assigned from face: front={int(move_front.sum())} back={int(move_back.sum())}")

    valid = assigned["face_head"].copy()
    rgb = arr[..., :3].astype(np.float32)
    rgb_fill = rgb.copy()
    for _ in range(200):
        hole_now = feat_all & (~valid)
        if not hole_now.any():
            break
        s = np.zeros_like(rgb_fill); cnt = np.zeros(valid.shape, np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                sv = np.roll(np.roll(valid, dy, 0), dx, 1)
                sr = np.roll(np.roll(rgb_fill, dy, 0), dx, 1)
                s += sr * sv[..., None]; cnt += sv
        new = hole_now & (cnt > 0)
        if not new.any():
            break
        rgb_fill[new] = s[new] / cnt[new][:, None]
        valid |= new

    def make_rgba(mask, inpaint=False):
        out = np.zeros((H, W, 4), np.uint8)
        out[..., :3][mask] = arr[..., :3][mask]
        out[..., 3][mask] = A[mask]
        if inpaint:
            out[..., :3][feat_all] = np.clip(rgb_fill[feat_all], 0, 255).astype(np.uint8)
            out[..., 3][feat_all] = 255
        return Image.fromarray(out, "RGBA")

    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    out_dir = os.path.join(OUT_ROOT, f"outfit{tag}")
    parts_dir = os.path.join(out_dir, "parts")
    os.makedirs(parts_dir, exist_ok=True)
    for old in os.listdir(parts_dir):
        if old.endswith(".png"):
            os.remove(os.path.join(parts_dir, old))
    psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
    for name in order:
        img = make_rgba(assigned[name], inpaint=(name == "face_head"))
        bbox = img.getbbox()
        if not bbox:
            print("  EMPTY:", name)
            continue
        PixelLayer.frompil(img.crop(bbox), psd, name=name, top=bbox[1], left=bbox[0])
        img.save(os.path.join(parts_dir, name + ".png"))
        print(f"   {name:<12} bbox {bbox} px={int(assigned[name].sum())}")
    feat_dil = ndi.binary_dilation(feat_all, iterations=4)
    for i, (cx, cy, rx, ry) in enumerate(E):
        name = "cheek_L" if i == 0 else "cheek_R"
        em = c.ell(cx, cy, rx, ry) & opaque & ~feat_dil
        blush_like = (c.R > 190) & (c.G > 110) & (c.B > 85)
        em &= blush_like
        rgba = np.zeros((H, W, 4), np.uint8)
        soft = ndi.gaussian_filter(em.astype(np.float32), sigma=4)
        soft = np.clip((soft - 0.15) / 0.85, 0, 1)
        m = em & c.opaque
        rgba[..., :3][m] = arr[..., :3][m]
        rgba[..., 3][m] = (soft[m] * 255).astype(np.uint8)
        out = Image.fromarray(rgba, "RGBA")
        bbox = out.getbbox()
        PixelLayer.frompil(out.crop(bbox), psd, name=name, top=bbox[1], left=bbox[0])
        out.save(os.path.join(parts_dir, name + ".png"))
        print(f"   {name:<12} bbox {bbox} (overlay)")

    psd_path = os.path.join(out_dir, f"yunguo_{tag}_layers.psd")
    psd.save(psd_path)
    print(f"[{tag}] saved {psd_path} {os.path.getsize(psd_path)//1024}KB")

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
    print(f"[{tag}] recompose: max rgb diff {int(diff.max())} mean {float(diff.mean()):.4f} max alpha diff {int(diffa.max())}")

    # 自检拼版
    all_names = order + (["cheek_L", "cheek_R"] if E else [])
    cols, cell = 6, 260
    rows = (len(all_names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 20)), (246, 246, 246))
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(all_names):
        p = os.path.join(parts_dir, name + ".png")
        if not os.path.exists(p):
            continue
        img = Image.open(p).convert("RGBA")
        bb = img.getbbox()
        if bb:
            img = img.crop(bb)
        bg = Image.new("RGBA", img.size, (235, 235, 235, 255))
        dd = ImageDraw.Draw(bg); s = 20
        for yy in range(0, img.height, s):
            for xx in range(0, img.width, s):
                if (xx // s + yy // s) % 2 == 0:
                    dd.rectangle([xx, yy, xx + s - 1, yy + s - 1], fill=(208, 208, 208, 255))
        bg.alpha_composite(img)
        bg.thumbnail((cell - 8, cell - 8))
        x, y = (i % cols) * cell, (i // cols) * (cell + 20)
        sheet.paste(bg.convert("RGB"), (x + 4, y + 18))
        d.text((x + 6, y + 3), name, fill=(20, 20, 20))
    sheet.save(os.path.join(c.dir, "sheet.png"))
    print(f"[{tag}] sheet saved")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    builders = {"01": def_01, "02": def_02, "03": def_03, "04": def_04}
    for k, fn in builders.items():
        if arg in ("all", k):
            split_one(k, fn)