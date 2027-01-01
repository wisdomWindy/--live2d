# -*- coding: utf-8 -*-
"""Build "mianduoli": 《星布谷地》绵朵莉 — VTube Studio-ready Live2D rig.

Pipeline (adapted from the verified yunguo project builder, same Al2d toolchain):

  PSD (art/mianduoli pipeline) -> .cmo3 (al2d.rigkit + cmo3writer) -> Umamo -> .moc3 v5
  -> physics3.json -> model3.json groups -> Cubism Core render checks

Rig features
  * coherent head sheet: front curls / headband / bow / face / ears / back hair / features each in
    their own depth layer of the head turn, nested under a neck-pivot head tilt and root body rotations
  * blink: commercial two-piece eyelid rig (eyelash-* + eye-lidlow-*), not a squashed oval cover:
    the upper lash layer carries a block of lid skin above it; its top stays pinned to the forehead
    and the lash line + skin below it drop down column by column along the measured closed-lash arc
    (b_rest -> yL(x), curves in model/eye_curves.json).  The lower lid strip rises by rise(x) so its
    top edge meets the lowered lash line at yL+2; the eye white / iris are never squashed and the
    lash arc keeps its curved shape at every intermediate EyeOpen value.
  * eye smile: both warps reuse the same closed forms via ParamEye*Smile (happy closed eyes)
  * gaze: iris + separate highlight layer (eye-hl-*) move together, highlight with slight parallax
  * mouth: closed smile line -> small "o" -> wide open (skin / inner / teeth / tongue), plus MouthForm
  * brows: ParamBrow*Y raise/lower
  * sway: sheep ears, side curls, bangs, top horn curl, bow, back hair (nested inside the head turn)
  * arms: one continuous mesh per arm, three nested weighted warps (shoulder -> elbow -> wrist)
  * breathing: scale around the feet (warps + root meshes)
  * physics: ears/curls, bow, back hair pendulums driven by head/body angles

Run from the project root:
    python tools/build_mianduoli.py [--install]
"""
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import cv2
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
AL2D_ROOT = os.environ.get("AL2D_ROOT", str(ROOT / "tools" / "vendor" / "Al2d"))
if AL2D_ROOT not in sys.path:
    sys.path.insert(0, AL2D_ROOT)
os.environ.setdefault("PYTHONPATH", AL2D_ROOT)

from al2d import l2dcore, physics, rigkit  # noqa: E402
from al2d import cmo3writer as _cmo3writer  # noqa: E402
from al2d.cmo3writer import Rotation  # noqa: E402
from al2d.rigkit import (STANDARD_PARAMETERS, Head, Tuning, add_axis, box_around, drawn_box,  # noqa: E402
                         on_canvas, rig_sway, rig_turn)

# Alpha bleed for GPU/bilinear texture sampling at part boundaries (prevents hairline cracks).
if not getattr(_cmo3writer.extend_edge_colour, "_mianduoli_alpha_bleed", False):
    _previous_extend = _cmo3writer.extend_edge_colour

    def _extend_with_alpha(rgba, reach=8):
        out = _previous_extend(rgba, reach)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        out[..., 3] = cv2.dilate(out[..., 3], kernel)
        return out

    _extend_with_alpha._mianduoli_alpha_bleed = True
    _cmo3writer.extend_edge_colour = _extend_with_alpha

NAME = "mianduoli"
PSD = ROOT / "model" / "mianduoli_layers.psd"
BUILD_DIR = ROOT / "work" / "build"
FINAL_MODEL_DIR = ROOT / "model" / "vts" / NAME
FINAL_CMO3 = ROOT / "model" / f"{NAME}.cmo3"
CHECK_DIR = ROOT / "checks"

# ---------------------------------------------------------------------------
#  Layers
# ---------------------------------------------------------------------------
HAIR_FRONT_LAYERS = ["hair-side-r", "hair-bang-center", "hair-horn", "hair-bang-l", "hair-side-l"]
HEADBAND_BOW = ["headband", "bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail"]
CURL_LAYERS = ["hair-side-l", "hair-side-r"]
BANG_LAYERS = ["hair-bang-center", "hair-bang-l"]
BOW_LAYERS = ["bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail"]
EAR_LAYERS = ["ear-r", "ear-l", "ear-tuft-r", "ear-tuft-l"]
SKULL_LAYERS = ["face", "ear-l", "ear-r", "ear-tuft-l", "ear-tuft-r", "hair-back"]
FEATURE_LAYERS = [
    "eyelid-skin-l", "eyelid-skin-r", "eyewhite-l", "iris-l", "eye-hl-l", "eyewhite-r", "iris-r", "eye-hl-r",
    "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue", "mouth-close", "mouth-o",
    "cheek-l", "cheek-r", "eye-lidlow-l", "eye-lidlow-r", "eyelash-l", "eyelash-r",
    "hair-near-eye", "eyebrow-l", "eyebrow-r",
]
SQUASH_HIDDEN_AT_PSD_REST = ("mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue", "mouth-o")
BODY_LAYERS = ["petticoat", "leg-r", "leg-l", "shoe-r", "shoe-l", "dress", "dress-lace", "apron-belt",
               "pouch", "pouch-bow", "bell", "bell-pom-r", "bell-pom-l", "neck", "collar-r", "collar-l",
               "neck-ribbon"]

MOUTH_CX = 686.0
BREATH_PIVOT_Y = 1688.0
BREATH_SCALE = 0.008
BOW_KNOT = (900.0, 214.0)

TUNING = Tuning(
    turn_face_middle=(44.0, 24.0),
    turn_face_edge=(9.0, 5.0),
    turn_squeeze=0.060,
    turn_nose_extra=(9.0, 5.0),
    turn_hair=(40.0, 20.0),
    turn_back=(-13.0, -6.0),
    turn_neck=0.0,
    hair_hang=300.0,
    tilt_angle=4.0,
    tilt_pivot=0.09,
)

# Arm joint layout for the chibi arms (whole arm = one mesh: sleeve + hand).
ARM_GEOM = {
    "r": {
        "mesh": "arm-r", "p0": (535.0, 868.0), "p1": (265.0, 1072.0),
        "shoulder": {"name": "arm_r_shoulder", "deformer": "WarpArmRShoulder", "param": "ParamArmR",
                     "pivot": (520.0, 884.0), "start_s": 0.02, "ramp": 0.34, "angles": (-38.0, 0.0, 38.0)},
        "elbow": {"name": "arm_r_elbow", "deformer": "WarpArmRElbow", "param": "ParamArmRElbow",
                  "pivot": (392.0, 982.0), "start_s": 0.44, "ramp": 0.32, "angles": (-26.0, 0.0, 26.0)},
        "wrist": {"name": "arm_r_hand", "deformer": "WarpArmRWrist", "param": "ParamArmRWrist",
                  "pivot": (312.0, 1042.0), "start_s": 0.74, "ramp": 0.22, "angles": (-22.0, 0.0, 22.0)},
    },
    "l": {
        "mesh": "arm-l", "p0": (842.0, 868.0), "p1": (1108.0, 1072.0),
        "shoulder": {"name": "arm_l_shoulder", "deformer": "WarpArmLShoulder", "param": "ParamArmL",
                     "pivot": (858.0, 884.0), "start_s": 0.02, "ramp": 0.34, "angles": (38.0, 0.0, -38.0)},
        "elbow": {"name": "arm_l_elbow", "deformer": "WarpArmLElbow", "param": "ParamArmLElbow",
                  "pivot": (985.0, 982.0), "start_s": 0.44, "ramp": 0.32, "angles": (26.0, 0.0, -26.0)},
        "wrist": {"name": "arm_l_hand", "deformer": "WarpArmLWrist", "param": "ParamArmLWrist",
                  "pivot": (1066.0, 1042.0), "start_s": 0.74, "ramp": 0.22, "angles": (22.0, 0.0, -22.0)},
    },
}

PARAMS = list(STANDARD_PARAMETERS) + [
    ("ParamAngry", "Angry", 0.0, 1.0, 0.0, "NONE"),
    ("ParamArmL", "Arm L", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmR", "Arm R", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmLElbow", "Arm L Elbow", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmLWrist", "Arm L Wrist", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmRElbow", "Arm R Elbow", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmRWrist", "Arm R Wrist", -10.0, 10.0, 0.0, "NONE"),
]


# ---------------------------------------------------------------------------
#  Binding helpers
# ---------------------------------------------------------------------------
def squash_mesh(mesh, parameter, pivot_y):
    """Squash an open feature vertically toward `pivot_y` as the parameter closes."""
    rest = mesh.vertices.astype(np.float64).copy()
    ys = rest[:, 1]
    closed = rest.copy()
    closed[:, 1] = pivot_y + (ys - pivot_y) * 0.002
    mesh.bind(parameter, [0.0, 1.0])
    mesh.set_form(0, closed)
    mesh.set_form(1, rest)


def bind_line_reveal(mesh, parameter, pivot_y, hold_until=0.35, gone_at=0.65):
    """Closed-eye / closed-mouth line: full while closed, then shrinks away as the feature opens."""
    rest = mesh.vertices.astype(np.float64).copy()
    ys = rest[:, 1]
    collapsed = rest.copy()
    collapsed[:, 1] = pivot_y
    keys = [0.0, hold_until, gone_at, 1.0]
    mesh.bind(parameter, keys)
    mesh.set_form(0, rest)
    mesh.set_form(1, rest)
    mesh.set_form(2, collapsed)
    mesh.set_form(3, collapsed)


def bind_eye_gaze(mesh, gaze_x_param, gaze_y_param, reach_x=6.0, reach_y=3.6):
    """Iris / highlight mesh: follows gaze only (the eye-cover layer handles closing)."""
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(gaze_x_param, [-1.0, 0.0, 1.0])
    mesh.bind(gaze_y_param, [-1.0, 0.0, 1.0])
    for ix, dx in enumerate((-reach_x, 0.0, reach_x)):
        for iy, dy in enumerate((reach_y, 0.0, -reach_y)):   # +Y = look up (canvas y down)
            shape = rest.copy()
            shape[:, 0] += dx
            shape[:, 1] += dy
            mesh.set_form((ix, iy), shape)


def bind_eye_blink(project, meshes, P, side, curves, angry_parameter):
    """Commercial two-piece blink for one eye, driven by the shared curves from prepare_layers.py.

    Upper layer (eyelash-*): a block of lid skin above the original open-eye lashes.  Its top row is
    pinned to the forehead (the skin block stretches) while every column below moves down by drop(x),
    so the curved lash line slides down along yL(x) without ever being flattened.  The outer lash
    tail is trimmed toward the closed line (tail_keep) so it does not hang far below the closed eye.
    Lower layer (eye-lidlow-*): skin strip under the eye; bottom feather pinned, top edge rises by
    rise(x) and meets the upper lash at yL(x)+2.  EyeSmile reuses the same closed forms.
    """
    tag = side.upper()
    xs = np.asarray(curves["xs"], np.float64)
    b_arr = np.asarray(curves["b_rest"], np.float64)
    yl_arr = np.asarray(curves["yL"], np.float64)
    strip_arr = np.asarray(curves["strip_top"], np.float64)
    open_p = P[f"ParamEye{tag}Open"]
    smile_p = P[f"ParamEye{tag}Smile"]

    # ---- upper: lash + skin block drops down ----
    lash = meshes[f"eyelash-{side}"]
    upper = project.add_warp(f"bl_lash_{side}", f"WarpBlinkLash{tag}", box_around(lash.vertices),
                             cols=24, rows=28)
    x, y = upper.rest[..., 0], upper.rest[..., 1]
    b_cur = np.interp(x, xs, b_arr)
    b_rest = b_cur
    yl = np.interp(x, xs, yl_arr)
    drop = yl - b_rest
    # 线性拉伸：皮肤块顶边 466 固定，底边 b_rest(x) 落到闭眼线 yL(x)；
    # b_rest 以下的睫毛整体下移 drop，同时闭眼时沿 yL 压薄到 LASH_THIN（原睁开时的上睫毛毛簇压成细弧线）。
    top_y = 466.0
    share = np.clip((y - top_y) / np.maximum(b_cur - top_y, 1.0), 0.0, 1.0)
    LASH_THIN = 0.58
    closed = upper.rest.copy()
    closed_y = np.where(y <= b_cur, y + drop * share, yl + (y - b_cur) * LASH_THIN)
    closed[..., 1] = closed_y
    # 外眼角垂下来的长睫毛尾：超过闭眼线太多会显得拖沓，按 tail_keep 收短（主弧不动）
    tail_keep = 0.30
    below = np.maximum(closed[..., 1] - (yl + 4.0), 0.0)
    closed[..., 1] -= below * (1.0 - tail_keep)
    upper.bind(open_p, [0.0, 1.0])
    upper.set_form(0, closed)
    upper.set_form(1, upper.rest.copy())

    # EyeSmile 三关键帧：0 = 睁眼；0.5 = 微笑眯眼（上睑只轻压 22%，下睑主动上抬 55% 挤起卧蚕侧，
    # 而不是像旧版那样只把上睑压下 50% 变成困倦死鱼眼）；1 = 弯月笑眼闭眼。
    # 对已闭合（开眼关键帧=0）的状态，0.5 保持闭合形状，避免下睑继续上抬盖过闭眼睫毛线。
    smile_keys = [0.0, 0.5, 1.0]

    def upper_smile(shape, key, values, closed_form=closed):
        k = float(key)
        if k >= 1.0:
            return closed_form.copy()
        if k <= 0.0:
            return shape
        if float(values[0]) >= 0.999:
            return upper.rest + 0.22 * (closed - upper.rest)
        return shape
    add_axis(upper, smile_p, smile_keys, upper_smile)
    lash.parent = upper

    # ---- lower: skin strip rises up to meet the lash ----
    lid = meshes[f"eye-lidlow-{side}"]
    lower = project.add_warp(f"bl_lid_{side}", f"WarpBlinkLid{tag}", box_around(lid.vertices),
                             cols=24, rows=8)
    xl, ylw = lower.rest[..., 0], lower.rest[..., 1]
    rise = np.interp(xl, xs, strip_arr) - (np.interp(xl, xs, yl_arr) + 2.0)
    whole_to = float(strip_arr.max()) + 2.0
    share_l = np.clip((lower.box[3] - ylw) / max(lower.box[3] - whole_to, 1.0), 0.0, 1.0)
    closed_l = lower.rest.copy()
    closed_l[..., 1] -= rise * share_l
    # 下睑只在眨眼最后 30% 才快速上抬收边：半睁 0.5/0.75 时下睑停在原位，虹膜下缘保持完整圆弧不被切平；
    # 闭眼末段上抬与上睑会合，闭合干净。
    lower.bind(open_p, [0.0, 0.30, 1.0])
    lower.set_form(0, closed_l)
    lower.set_form(1, lower.rest.copy())
    lower.set_form(2, lower.rest.copy())

    def lower_smile(shape, key, values, closed_form=closed_l):
        k = float(key)
        if k >= 1.0:
            return closed_form.copy()
        if k <= 0.0:
            return shape
        if float(values[0]) >= 0.999:
            mid = lower.rest.copy()
            mid[..., 1] -= 0.55 * rise * share_l
            return mid
        return shape
    add_axis(lower, smile_p, smile_keys, lower_smile)
    # Angry axis: slant the upper lash/skin down toward the nose side and pull the lower
    # lid up slightly, giving a sharp glaring eye instead of a sleepy half-lid.
    angry_p = P[f"ParamEye{tag}Angry"] if f"ParamEye{tag}Angry" in P else angry_parameter
    x_center = 0.5 * (float(xs[0]) + float(xs[-1]))
    halfw = 0.5 * (float(xs[-1]) - float(xs[0]))
    dir_ = 1.0 if side == "r" else -1.0

    def upper_angry(shape, key, values):
        if key <= 0.0:
            return shape
        open_val = float(values[0])
        if open_val <= 0.02:
            return shape
        scale = min(1.0, open_val / 0.55)
        out = np.asarray(shape, np.float64).copy()
        xr, yr = upper.rest[..., 0], upper.rest[..., 1]
        b = np.interp(xr, xs, b_arr)
        w = np.clip((yr - 466.0) / np.maximum(b - 466.0, 1.0), 0.0, 1.0)
        inw = np.clip(dir_ * (xr - x_center) / halfw, -1.0, 1.0)
        out[..., 1] += w * scale * (7.0 + 13.0 * inw)
        return out

    add_axis(upper, angry_p, [0.0, 1.0], upper_angry)

    def lower_angry(shape, key, values):
        if key <= 0.0:
            return shape
        open_val = float(values[0])
        if open_val <= 0.02:
            return shape
        scale = min(1.0, open_val / 0.55)
        out = np.asarray(shape, np.float64).copy()
        xr, yr = lower.rest[..., 0], lower.rest[..., 1]
        inw = np.clip(dir_ * (xr - x_center) / halfw, -1.0, 1.0)
        w_l = np.clip((lower.box[3] - yr) / max(lower.box[3] - whole_to, 1.0), 0.0, 1.0)
        out[..., 1] -= w_l * scale * (4.0 + 3.5 * inw)
        return out

    add_axis(lower, angry_p, [0.0, 1.0], lower_angry)
    lid.parent = lower
    return upper, lower


def bind_brows(mesh, parameter, angry_parameter, side, cx, up=7.0, down=7.0, slant=10.0):
    rest = mesh.vertices.astype(np.float32).copy()
    mesh.bind(parameter, [-1.0, 0.0, 1.0])
    lower = rest.copy()
    lower[:, 1] += down
    higher = rest.copy()
    higher[:, 1] -= up
    mesh.set_form(0, lower)
    mesh.set_form(1, rest)
    mesh.set_form(2, higher)
    halfw = max(1.0, 0.5 * (float(rest[:, 0].max()) - float(rest[:, 0].min())))
    cy = float(rest[:, 1].mean())
    dir_ = 1.0 if side == "r" else -1.0

    def brow_angry(shape, key, values):
        if key <= 0.0:
            return shape
        out = np.asarray(shape, np.float64).copy()
        t = np.clip((out[:, 0] - cx) / halfw, -1.0, 1.0)
        out[:, 0] = cx + (out[:, 0] - cx) * 0.94
        out[:, 1] = cy + (out[:, 1] - cy) * 1.28 + 2.0 + slant * dir_ * t
        return out

    add_axis(mesh, angry_parameter, [0.0, 1.0], brow_angry)


def bind_mouth_form(mouth_parts, mouth_close, mouth_o, parameter, mouth_cx=MOUTH_CX):
    """MouthForm (-1 pout .. +1 wide smile) for the open mouth, the 'o' and the closed line."""
    def mouth_shape(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        width = {-1.0: 0.78, 0.0: 1.0, 1.0: 1.12}[float(key)]
        out[:, 0] = mouth_cx + (out[:, 0] - mouth_cx) * width
        if float(key) < 0:
            t = np.clip(np.abs(out[:, 0] - mouth_cx) / 50.0, 0.0, 1.0)
            out[:, 1] += 6.5 * t * t
        elif float(key) > 0:
            t = np.clip(np.abs(out[:, 0] - mouth_cx) / 50.0, 0.0, 1.0)
            out[:, 1] -= 3.0 * t * t
        return out

    def line_shape(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        t = np.clip(np.abs(out[:, 0] - mouth_cx) / 46.0, 0.0, 1.0) ** 1.4
        if float(key) > 0:
            out[:, 1] -= 5.5 * t            # corners lift: a wider smile
        elif float(key) < 0:
            out[:, 1] += 15.0 * t           # corners drop: a clear pout / frown
            out[:, 0] = mouth_cx + (out[:, 0] - mouth_cx) * 0.80
        return out

    for mesh in mouth_parts:
        add_axis(mesh, parameter, [-1.0, 0.0, 1.0], mouth_shape)
    add_axis(mouth_o, parameter, [-1.0, 0.0, 1.0], mouth_shape)
    add_axis(mouth_close, parameter, [-1.0, 0.0, 1.0], line_shape)


def bind_mouth_angry(mesh, parameter, mouth_cx=MOUTH_CX, drop=9.0):
    """Extra frown on the closed mouth line while ParamAngry is on (only when mouth is closed;
    if the camera/lip-sync opens the mouth, the closed-line reveal stays untouched)."""
    def mouth_angry(shape, key, values):
        if key <= 0.0:
            return shape
        if len(values) > 0 and float(values[0]) > 0.20:
            return shape
        out = np.asarray(shape, np.float64).copy()
        t = np.clip(np.abs(out[:, 0] - mouth_cx) / 46.0, 0.0, 1.0) ** 1.4
        out[:, 1] += drop * t
        out[:, 0] = mouth_cx + (out[:, 0] - mouth_cx) * 0.92
        return out
    add_axis(mesh, parameter, [0.0, 1.0], mouth_angry)


def squash_mesh_keys(mesh, parameter, pivot_y, keys, factors):
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(parameter, keys)
    for index, factor in enumerate(factors):
        shape = rest.copy()
        shape[:, 1] = pivot_y + (shape[:, 1] - pivot_y) * factor
        mesh.set_form(index, shape)


def breath_shape(shape, key, values):
    out = np.asarray(shape, np.float64).copy()
    out[..., 1] = BREATH_PIVOT_Y + (out[..., 1] - BREATH_PIVOT_Y) * (1.0 + BREATH_SCALE * float(key))
    return out


def bind_breath_mesh(mesh, parameter):
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(parameter, [0.0, 0.5, 1.0])
    for index, key in enumerate((0.0, 0.5, 1.0)):
        mesh.set_form(index, breath_shape(rest, key, ()))


def weighted_arm_warp(project, name, deformer_id, box, parameter, pivot, p0, p1,
                      start_s, ramp, angles, parent, cols=20, rows=16):
    """Nested limb warp: rotates the grid smoothly from weight 0 at the joint to 1 below it."""
    warp = project.add_warp(name, deformer_id, box, cols=cols, rows=rows, parent=parent)
    warp.bind(parameter, [-10.0, 0.0, 10.0])
    x, y = warp.rest[..., 0], warp.rest[..., 1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    s = ((x - p0[0]) * dx + (y - p0[1]) * dy) / float(dx * dx + dy * dy)
    t = np.clip((s - start_s) / ramp, 0.0, 1.0)
    w = t * t * (3.0 - 2.0 * t)
    for index, angle in enumerate(angles):
        a = math.radians(angle) * w
        rx, ry = x - pivot[0], y - pivot[1]
        nx = pivot[0] + rx * np.cos(a) - ry * np.sin(a)
        ny = pivot[1] + rx * np.sin(a) + ry * np.cos(a)
        warp.set_form(index, np.stack([nx, ny], axis=-1))
    return warp


# ---------------------------------------------------------------------------
#  Character-specific accessory warps (nested under the head turn)
# ---------------------------------------------------------------------------
def rig_horn(project, parameter, mesh, amount=4.0):
    """Top horn curl: base stays on the head, crown sways."""
    box = box_around(mesh.vertices)
    warp = project.add_warp("sw_horn", "WarpHairFrontHorn", box, cols=8, rows=8)
    warp.bind(parameter, [-1.0, 0.0, 1.0])
    left, top, right, bottom = drawn_box(mesh)
    y = warp.rest[..., 1]
    depth = np.clip((bottom - y) / max(bottom - top, 1.0), 0.0, 1.0) ** 1.5
    for index, sign in ((0, -1.0), (2, 1.0)):
        form = warp.rest.copy()
        form[..., 0] += sign * amount * depth
        warp.set_form(index, form)
    mesh.parent = warp
    return warp


def rig_bow_sway(project, parameter, members, knot=BOW_KNOT, amount=5.0):
    """Bow wings/tail flap vertically around the knot."""
    pts = np.concatenate([m.vertices for m in members])
    warp = project.add_warp("sw_bow", "WarpHairFrontBow", box_around(pts), cols=10, rows=10)
    warp.bind(parameter, [-1.0, 0.0, 1.0])
    x, y = warp.rest[..., 0], warp.rest[..., 1]
    d = np.sqrt((x - knot[0]) ** 2 + (y - knot[1]) ** 2)
    depth = np.clip(d / 185.0, 0.0, 1.0) ** 1.3
    for index, sign in ((0, -1.0), (2, 1.0)):
        form = warp.rest.copy()
        form[..., 1] += sign * amount * depth
        warp.set_form(index, form)
    for m in members:
        m.parent = warp
    return warp


def rig_ears_sway(project, parameter, members, amount=7.5):
    """Droopy sheep ears + ear-root tufts swing up/down around their roots on the head."""
    pts = np.concatenate([m.vertices for m in members])
    warp = project.add_warp("sw_ears", "WarpHairSideEars", box_around(pts), cols=16, rows=10)
    warp.bind(parameter, [-1.0, 0.0, 1.0])
    x, y = warp.rest[..., 0], warp.rest[..., 1]
    dr = np.clip((490.0 - x) / (490.0 - 236.0), 0.0, 1.0)      # right ear (screen left): root ~x490 -> tip ~236
    dl = np.clip((x - 870.0) / (1157.0 - 870.0), 0.0, 1.0)     # left ear (screen right): root ~x870 -> tip ~1157
    depth = np.maximum(dr, dl) ** 1.5
    for index, sign in ((0, -1.0), (2, 1.0)):
        form = warp.rest.copy()
        form[..., 1] += sign * amount * depth
        warp.set_form(index, form)
    for m in members:
        m.parent = warp
    return warp


# ---------------------------------------------------------------------------
#  Rig
# ---------------------------------------------------------------------------
def rig(project, meshes, P, size):
    # ---- eyes: gaze moves iris/highlight; upper lash + lower lid meet for blink / smile ----
    with open(ROOT / "model" / "eye_curves.json", encoding="utf-8") as fh:
        eye_curves = json.load(fh)
    for side, tag in (("l", "L"), ("r", "R")):
        bind_eye_gaze(meshes[f"iris-{side}"], P["ParamEyeBallX"], P["ParamEyeBallY"], reach_x=17.0, reach_y=9.5)
        bind_eye_gaze(meshes[f"eye-hl-{side}"], P["ParamEyeBallX"], P["ParamEyeBallY"], reach_x=15.5, reach_y=7.8)
        bind_eye_blink(project, meshes, P, side, eye_curves[side], P["ParamAngry"])

    # ---- mouth: closed smile -> small 'o' -> wide open ----
    mouth_open_y = 626.0
    mouth_o_y = 628.0
    mouth_close_y = 626.0
    mouth_parts = [meshes[n] for n in ("mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue")]
    for mesh in mouth_parts:
        squash_mesh_keys(mesh, P["ParamMouthOpenY"], mouth_open_y,
                         [0.0, 0.28, 0.40, 0.58, 0.80, 1.0],
                         [0.002, 0.002, 0.12, 0.52, 0.86, 1.0])
    squash_mesh_keys(meshes["mouth-o"], P["ParamMouthOpenY"], mouth_o_y,
                     [0.0, 0.10, 0.24, 0.37, 0.48, 1.0],
                     [0.002, 0.58, 1.0, 1.0, 0.002, 0.002])
    bind_line_reveal(meshes["mouth-close"], P["ParamMouthOpenY"], pivot_y=mouth_close_y, hold_until=0.15, gone_at=0.45)
    bind_mouth_form(mouth_parts, meshes["mouth-close"], meshes["mouth-o"], P["ParamMouthForm"], mouth_cx=MOUTH_CX)
    bind_mouth_angry(meshes["mouth-close"], P["ParamAngry"], mouth_cx=MOUTH_CX)

    # ---- brows ----
    for side in ("l", "r"):
        bm = meshes[f"eyebrow-{side}"]
        bcx = 0.5 * (float(bm.vertices[:, 0].min()) + float(bm.vertices[:, 0].max()))
        bind_brows(bm, P["ParamBrowLY" if side == "l" else "ParamBrowRY"],
                   P["ParamAngry"], side, bcx)

    # ---- sway warps (created first; rig_turn below climbs to their tops and nests them) ----
    rig_sway(project, P["ParamHairSide"], "sw_curls", "WarpHairSides",
             [meshes[n] for n in CURL_LAYERS], 6.0, 300.0, 545.0, cols=8, rows=10, power=1.6)
    rig_sway(project, P["ParamHairFront"], "sw_bangs", "WarpHairFrontBangs",
             [meshes[n] for n in BANG_LAYERS], 4.0, 275.0, 500.0, cols=8, rows=10, power=1.6)
    rig_sway(project, P["ParamHairBack"], "sw_hair_back", "WarpHairBackCurls",
             [meshes["hair-back"]], 4.5, 200.0, 760.0, cols=8, rows=10, power=1.4)
    rig_horn(project, P["ParamHairFront"], meshes["hair-horn"], amount=4.0)
    rig_bow_sway(project, P["ParamHairFront"], [meshes[n] for n in BOW_LAYERS], knot=BOW_KNOT, amount=5.0)
    rig_ears_sway(project, P["ParamHairSide"], [meshes[n] for n in EAR_LAYERS], amount=7.5)

    # ---- head: layered depth (features / nose / hair front / skull=face+ears+back hair) ----
    class _Proxy:
        pass

    proxy = _Proxy()
    hair_a = np.zeros((size[1], size[0]), np.uint8)
    for n in ["hair-side-r", "hair-bang-center", "hair-horn", "hair-bang-l", "hair-side-l", "headband"]:
        hair_a = np.maximum(hair_a, on_canvas(meshes[n], size))
    ys, xs = np.nonzero(hair_a > 40)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    proxy.origin = (int(x0), int(y0))
    proxy.image = np.dstack([np.zeros((y1 - y0 + 1, x1 - x0 + 1, 3), np.uint8), hair_a[y0:y1 + 1, x0:x1 + 1]])
    mm = dict(meshes)
    mm["front hair"] = proxy
    head = Head(mm, TUNING, neck_bottom=752.0, hair_pinned=False)

    eyes = [drawn_box(meshes[n]) for n in ("eyewhite-l", "eyewhite-r")]
    eye_level = float(np.mean([(b[1] + b[3]) / 2.0 for b in eyes]))
    face = drawn_box(meshes["face"])
    head_cx = 687.5
    head.centre = np.float64([head_cx, eye_level])
    head.radius = np.float64([(face[2] - face[0]) / 2.0 * 1.06, (head.chin - eye_level) * 1.22])
    head.y_centre = eye_level
    head.hair_centre = np.float64([684.0, (144.0 + head.chin) / 2.0])
    head.hair_radius = np.float64([360.0, (head.chin - 144.0) / 2.0])
    print("head: eye_level %.1f chin %.1f face_top %.1f face %s" % (eye_level, head.chin, head.face_top, face))

    feature_shift = lambda points, x, y: head.skin_shift(points, x, y) * 0.62
    nose_shift = lambda points, x, y: head.nose_shift(points, x, y) * 0.72
    skull_shift = lambda points, x, y: head.skin_shift(points, x, y) * 0.14
    hair_shift = lambda points, x, y: head.hair_shift(points, x, y) * 0.40

    turn_features = rig_turn(project, P, "turn_features", "WarpTurnFeatures",
                             [meshes[n] for n in FEATURE_LAYERS], feature_shift, cols=16, rows=16)
    turn_nose = rig_turn(project, P, "turn_nose", "WarpTurnNose", [meshes["nose"]], nose_shift, cols=2, rows=2)
    turn_hair = rig_turn(project, P, "turn_hair", "WarpTurnHair",
                         [meshes[n] for n in HAIR_FRONT_LAYERS + HEADBAND_BOW], hair_shift, cols=12, rows=12)
    turn_skull = rig_turn(project, P, "turn_skull", "WarpTurnSkull",
                          [meshes[n] for n in SKULL_LAYERS], skull_shift, cols=14, rows=14)

    # ---- breathing ----
    for warp in (turn_features, turn_nose, turn_hair, turn_skull):
        add_axis(warp, P["ParamBreath"], [0.0, 0.5, 1.0], breath_shape)
    for n in BODY_LAYERS:
        bind_breath_mesh(meshes[n], P["ParamBreath"])

    # ---- head tilt around the neck (above the chin) ----
    tilt_pivot = (float(head.centre[0]), float(head.chin + 0.015 * (head.chin - head.face_top)))
    tilt = project.add_rotation("tilt_head", "RotationHeadTilt", tilt_pivot, handle=220.0)
    tilt.bind(P["ParamAngleZ"], [-30.0, 0.0, 30.0])
    tilt.set_form(0, Rotation.form(tilt_pivot, -TUNING.tilt_angle))
    tilt.set_form(1, Rotation.form(tilt_pivot, 0.0))
    tilt.set_form(2, Rotation.form(tilt_pivot, TUNING.tilt_angle))
    for warp in (turn_features, turn_nose, turn_hair, turn_skull):
        warp.parent = tilt

    # ---- root body rotations around the feet ----
    root_pivot = (681.0, 1688.0)
    root_z = project.add_rotation("root_sway_z", "RotationRootSwayZ", root_pivot, handle=260.0)
    root_z.bind(P["ParamBodyAngleZ"], [-10.0, 0.0, 10.0])
    root_z.set_form(0, Rotation.form(root_pivot, -1.0))
    root_z.set_form(1, Rotation.form(root_pivot, 0.0))
    root_z.set_form(2, Rotation.form(root_pivot, 1.0))
    root_x = project.add_rotation("root_lean_x", "RotationRootLeanX", root_pivot, handle=260.0, parent=root_z)
    root_x.bind(P["ParamBodyAngleX"], [-10.0, 0.0, 10.0])
    for index, angle in enumerate((-0.25, 0.0, 0.25)):
        root_x.set_form(index, Rotation.form(root_pivot, angle))
    root = project.add_rotation("root_lean_y", "RotationRootLeanY", root_pivot, handle=260.0, parent=root_x)
    root.bind(P["ParamBodyAngleY"], [-10.0, 0.0, 10.0])
    for index, angle in enumerate((-0.18, 0.0, 0.18)):
        root.set_form(index, Rotation.form(root_pivot, angle))

    tilt.parent = root
    for n in BODY_LAYERS:
        meshes[n].parent = root

    # ---- arms: smooth weighted limb warps ----
    arms = {}
    for side in ("r", "l"):
        geom = ARM_GEOM[side]
        box = box_around(meshes[geom["mesh"]].vertices)
        parent = root
        nodes = []
        for joint in ("shoulder", "elbow", "wrist"):
            spec = geom[joint]
            parent = weighted_arm_warp(project, spec["name"], spec["deformer"], box, P[spec["param"]],
                                       spec["pivot"], geom["p0"], geom["p1"], spec["start_s"], spec["ramp"],
                                       spec["angles"], parent)
            nodes.append(parent)
        meshes[geom["mesh"]].parent = parent
        arms[side] = nodes

    # ---- Part groups ----
    parts = {}
    for n in BODY_LAYERS:
        parts[n] = "Body"
    parts["arm-l"] = "ArmL"
    parts["arm-r"] = "ArmR"
    parts["face"] = "HeadFace"
    parts["nose"] = "HeadFace"
    for n in FEATURE_LAYERS:
        parts.setdefault(n, "HeadFace")
    for n in HAIR_FRONT_LAYERS:
        parts[n] = "HeadHair"
    for n in HEADBAND_BOW:
        parts[n] = "HeadBow"
    for n in EAR_LAYERS:
        parts[n] = "HeadEar"
    for n in ("hair-back",):
        parts[n] = "HeadBack"
    project.mesh_parts = parts

    return {"head": head, "turn_features": turn_features, "turn_nose": turn_nose,
            "turn_hair": turn_hair, "turn_skull": turn_skull, "tilt": tilt, "root": root,
            "arm_l": arms["l"][0], "arm_r": arms["r"][0]}


# ---------------------------------------------------------------------------
#  Physics
# ---------------------------------------------------------------------------
def physics_data():
    inputs = [
        ("ParamAngleX", "X", 55),
        ("ParamAngleZ", "Angle", 45),
        ("ParamBodyAngleZ", "Angle", 35),
    ]
    return physics.physics_file([
        physics.pendulum("PhysicsSetting1", "EarCurlSwing", "ParamHairSide",
                         length=5.5, delay=0.86, mobility=0.94, acceleration=1.4, scale=1.45, inputs=inputs),
        physics.pendulum("PhysicsSetting2", "BowSway", "ParamHairFront",
                         length=4.0, delay=0.84, mobility=0.9, acceleration=1.5, scale=1.05, inputs=inputs),
        physics.pendulum("PhysicsSetting3", "BackHairSway", "ParamHairBack",
                         length=4.5, delay=0.8, mobility=0.9, acceleration=1.5, scale=0.95, inputs=inputs),
    ])


# ---------------------------------------------------------------------------
#  Check pictures
# ---------------------------------------------------------------------------
def save_sheet(path, model, textures, poses, region, scale, cols):
    panels = []
    for label, pose in poses:
        model.pose(pose)
        image = l2dcore.render(model, textures, scale=scale, region=region)
        panels.append(rigkit.labelled(image, label))
    model.reset()
    while len(panels) % cols:
        panels.append(np.zeros_like(panels[0]))
    rows = [np.concatenate(panels[i:i + cols], axis=1) for i in range(0, len(panels), cols)]
    l2dcore.save_rgb(path, np.concatenate(rows, axis=0))


def reports(built):
    model, textures = built.model, built.textures
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    built.regions = rigkit.measure_regions(built.meshes, built.size)
    figure = built.regions["figure"]
    face = (420, 395, 960, 740)
    head = (200, 10, 1180, 800)
    full = (0, 0, 1373, 1717)

    rigkit.report_rest(built, {"ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0, "ParamMouthOpenY": 0.0},
                       skip_in_psd=SQUASH_HIDDEN_AT_PSD_REST)
    rigkit.report_positions(built)

    save_sheet(CHECK_DIR / "01_blink_sheet.png", model, textures,
               [(f"eyes open {v:.2f}", {"ParamEyeLOpen": v, "ParamEyeROpen": v})
                for v in (1.0, 0.75, 0.5, 0.25, 0.0)], face, 1.2, 5)
    save_sheet(CHECK_DIR / "02_mouth_sheet.png", model, textures,
               [(f"mouth open {v:.2f}", {"ParamMouthOpenY": v})
                for v in (0.0, 0.15, 0.3, 0.5, 0.75, 1.0)], face, 1.2, 3)
    save_sheet(CHECK_DIR / "02b_mouth_form_sheet.png", model, textures, [
        ("pout, closed", {"ParamMouthForm": -1.0, "ParamMouthOpenY": 0.0}),
        ("neutral, closed", {"ParamMouthForm": 0.0, "ParamMouthOpenY": 0.0}),
        ("smile, closed", {"ParamMouthForm": 1.0, "ParamMouthOpenY": 0.0}),
        ("pout, open", {"ParamMouthForm": -1.0, "ParamMouthOpenY": 0.8}),
        ("smile, open", {"ParamMouthForm": 1.0, "ParamMouthOpenY": 0.8}),
    ], face, 1.2, 5)
    save_sheet(CHECK_DIR / "03_brow_sheet.png", model, textures,
               [(f"brows {v:+.1f}", {"ParamBrowLY": v, "ParamBrowRY": v})
                for v in (-1.0, -0.5, 0.0, 0.5, 1.0)], face, 1.2, 5)
    save_sheet(CHECK_DIR / "03b_gaze_sheet.png", model, textures, [
        ("gaze centre", {"ParamEyeBallX": 0.0, "ParamEyeBallY": 0.0}),
        ("gaze left", {"ParamEyeBallX": -1.0, "ParamEyeBallY": 0.0}),
        ("gaze right", {"ParamEyeBallX": 1.0, "ParamEyeBallY": 0.0}),
        ("gaze up", {"ParamEyeBallX": 0.0, "ParamEyeBallY": 1.0}),
        ("gaze down", {"ParamEyeBallX": 0.0, "ParamEyeBallY": -1.0}),
    ], face, 1.2, 5)
    save_sheet(CHECK_DIR / "03c_eye_smile_sheet.png", model, textures, [
        ("eyes open", {"ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0}),
        ("smile 0.5", {"ParamEyeLSmile": 0.5, "ParamEyeRSmile": 0.5}),
        ("happy eyes", {"ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0}),
        ("wink smile", {"ParamEyeLOpen": 0.0, "ParamEyeLSmile": 1.0, "ParamEyeROpen": 1.0}),
        ("smile + tilt", {"ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0, "ParamAngleZ": 15.0}),
    ], face, 1.2, 5)

    poses = []
    for y in (30, 15, 0, -15, -30):
        for x in (-30, -15, 0, 15, 30):
            poses.append((f"X {x:+d}  Y {y:+d}", {"ParamAngleX": x, "ParamAngleY": y}))
    save_sheet(CHECK_DIR / "04_head_turn_5x5.png", model, textures, poses, head, 0.55, 5)
    save_sheet(CHECK_DIR / "05_head_tilt_sheet.png", model, textures,
               [(f"tilt {z:+d}", {"ParamAngleZ": z}) for z in (-30, -15, 0, 15, 30)], head, 0.6, 5)
    save_sheet(CHECK_DIR / "06_combined_sheet.png", model, textures, [
        ("neutral", {}),
        ("talk + look left", {"ParamAngleX": -18, "ParamAngleZ": -15, "ParamAngleY": 8, "ParamMouthOpenY": 0.6}),
        ("talk + look right", {"ParamAngleX": 18, "ParamAngleZ": 15, "ParamAngleY": -8, "ParamMouthOpenY": 0.85}),
        ("blink + tilt", {"ParamAngleZ": 20, "ParamEyeLOpen": 0.0, "ParamEyeROpen": 0.0}),
        ("happy + tilt", {"ParamAngleZ": -20, "ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0, "ParamMouthOpenY": 0.4}),
    ], figure, 0.42, 5)

    save_sheet(CHECK_DIR / "07_hair_sway_sheet.png", model, textures, [
        ("curls -1", {"ParamHairSide": -1.0}),
        ("curls 0", {"ParamHairSide": 0.0}),
        ("curls +1", {"ParamHairSide": 1.0}),
        ("bow -1", {"ParamHairFront": -1.0}),
        ("bow +1", {"ParamHairFront": 1.0}),
        ("back hair -1", {"ParamHairBack": -1.0}),
        ("back hair +1", {"ParamHairBack": 1.0}),
    ], head, 0.5, 4)
    save_sheet(CHECK_DIR / "08_body_breath_sheet.png", model, textures, [
        ("rest", {}),
        ("breath 0.5", {"ParamBreath": 0.5}),
        ("breath 1.0", {"ParamBreath": 1.0}),
        ("body Z -10", {"ParamBodyAngleZ": -10.0}),
        ("body Z +10", {"ParamBodyAngleZ": 10.0}),
        ("body X +10", {"ParamBodyAngleX": 10.0}),
        ("body Y +10", {"ParamBodyAngleY": 10.0}),
    ], figure, 0.4, 4)
    save_sheet(CHECK_DIR / "09_arms_sheet.png", model, textures, [
        ("arms rest", {}),
        ("arm L shoulder +10", {"ParamArmL": 10.0}),
        ("arm L elbow +10", {"ParamArmLElbow": 10.0}),
        ("arm L wrist +10", {"ParamArmLWrist": 10.0}),
        ("arm R shoulder +10", {"ParamArmR": 10.0}),
        ("arm R elbow +10", {"ParamArmRElbow": 10.0}),
        ("arm R wrist +10", {"ParamArmRWrist": 10.0}),
        ("arm L all +10", {"ParamArmL": 10.0, "ParamArmLElbow": 10.0, "ParamArmLWrist": 10.0}),
        ("arm R all +10", {"ParamArmR": 10.0, "ParamArmRElbow": 10.0, "ParamArmRWrist": 10.0}),
        ("cheer pose", {"ParamArmR": 8.0, "ParamArmRElbow": 5.0, "ParamArmRWrist": -5.0,
                        "ParamArmL": 8.0, "ParamArmLElbow": 5.0, "ParamArmLWrist": -5.0,
                        "ParamEyeLSmile": 0.8, "ParamEyeRSmile": 0.8, "ParamMouthOpenY": 0.5}),
    ], figure, 0.4, 4)

    # physics preview: a head-turn motion through Al2d's pendulum simulator
    data = physics_data()
    rigkit.report_physics(built, data, figure_scale=0.45)

    # blink / talk gifs for quick review
    blink_cycle = [{"ParamEyeLOpen": v, "ParamEyeROpen": v}
                   for v in (1, 1, 1, 0.8, 0.5, 0.2, 0, 0, 0.2, 0.5, 0.8, 1, 1)]
    rigkit.pose_gif(CHECK_DIR / "blink.gif", model, textures, face, 1.2, blink_cycle, frame_ms=70)
    talk = [0, 0, 0.4, 1, 0.3, 0.15, 0.6, 1, 0.7, 0.2, 0, 0]
    rigkit.pose_gif(CHECK_DIR / "talk.gif", model, textures, face, 1.2,
                    [{"ParamMouthOpenY": v} for v in talk], frame_ms=90)

    summary = {
        "name": NAME,
        "moc_version": int(model.file_version),
        "consistent": bool(model.consistent),
        "parameters": int(model.param_count),
        "parts": int(model.part_count),
        "drawables": int(model.drawable_count),
        "core_vertices": int(sum(len(v) for v in model.vertices_px())),
        "moc_bytes": os.path.getsize(built.model3_path.replace(".model3.json", ".moc3")),
        "model3": f"model/vts/{NAME}/{NAME}.model3.json",
        "bound_params": [p.id for p in rigkit.bound_parameters(built.project)],
    }
    (CHECK_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main():
    global NAME, PSD, BUILD_DIR, FINAL_MODEL_DIR, FINAL_CMO3, CHECK_DIR
    outfit = None
    args = sys.argv[1:]
    if "--outfit" in args:
        outfit = args[args.index("--outfit") + 1]
        outfit_dir = ROOT / "model" / "outfits" / outfit
        PSD = outfit_dir / f"{outfit}_layers.psd"
        if not PSD.exists():
            raise SystemExit(f"missing outfit PSD: {PSD}")
        NAME = f"mianduoli_{outfit}"
        BUILD_DIR = ROOT / "work" / f"build_{outfit}"
        FINAL_MODEL_DIR = ROOT / "model" / "vts" / NAME
        FINAL_CMO3 = ROOT / "model" / f"{NAME}.cmo3"
        CHECK_DIR = ROOT / "checks" / "outfits" / outfit
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if (BUILD_DIR / "runtime").exists():
        shutil.rmtree(BUILD_DIR / "runtime")
    spacing = {
        "eyewhite-l": 16, "eyewhite-r": 16, "iris-l": 10, "iris-r": 10, "eye-hl-l": 10, "eye-hl-r": 10,
        "mouth-skin": 12, "mouth-inner": 8, "mouth-teeth": 6, "mouth-tongue": 6, "mouth-o": 8,
        "mouth-close": 6, "eyelash-l": 6, "eyelash-r": 6, "eye-lidlow-l": 8, "eye-lidlow-r": 8,
        "hair-near-eye": 8,
        "eyebrow-l": 8, "eyebrow-r": 8, "eyelid-skin-l": 12, "eyelid-skin-r": 12,
        "face": 22, "nose": 10, "cheek-l": 14, "cheek-r": 14,
        "hair-side-l": 18, "hair-side-r": 18, "hair-bang-center": 18, "hair-horn": 10, "hair-bang-l": 18,
        "headband": 22, "bow-wing-r": 16, "bow-wing-l": 16, "bow-knot": 10, "bow-tail": 10,
        "hair-back": 26, "ear-r": 12, "ear-l": 12, "ear-tuft-r": 10, "ear-tuft-l": 10,
        "arm-l": 10, "arm-r": 10, "dress": 26, "dress-lace": 22, "petticoat": 24,
        "leg-r": 16, "leg-l": 16, "shoe-r": 16, "shoe-l": 16, "neck": 12,
        "collar-r": 14, "collar-l": 14, "neck-ribbon": 10, "bell": 14, "bell-pom-r": 10, "bell-pom-l": 10,
        "apron-belt": 20, "pouch": 18, "pouch-bow": 10,
    }
    built = rigkit.build(NAME, str(PSD), str(BUILD_DIR), rig=rig, mesh_spacing=spacing,
                         clipped_by={}, parameters=PARAMS)
    rigkit.convert(built, physics_data=physics_data(), install="--install" in sys.argv)
    reports(built)

    FINAL_CMO3.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(built.cmo3_path, FINAL_CMO3)
    runtime = BUILD_DIR / "runtime"
    FINAL_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for entry in runtime.iterdir():
        target = FINAL_MODEL_DIR / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, dirs_exist_ok=True)
        else:
            shutil.copyfile(entry, target)
    shutil.copyfile(BUILD_DIR / "hair.physics3.json", FINAL_MODEL_DIR / f"{NAME}.physics3.json")
    # idle / one-shot motions (reference: in-game sleepy standing idle) + model3 Motion groups
    sys.path.insert(0, str(ROOT / "tools"))
    import make_idle_motions
    make_idle_motions.install(FINAL_MODEL_DIR)
    if "--install" in sys.argv:
        # rigkit.convert 已把 moc3 等拷进 VTS 目录；这里再把 motions/animations 写进去，
        # 并给 VTS 的 <name>.vtube.json 设好默认待机动画（镜像目录若没有 vtube 模板，
        # 则复制基础模型模板并按新模型改 Name/ModelID/Model 字段）
        vts_target = Path(make_idle_motions.vts_models_dir()) / NAME
        vts_target.mkdir(parents=True, exist_ok=True)
        if outfit is not None and not (vts_target / f"{NAME}.vtube.json").exists():
            base_vtube = Path(make_idle_motions.vts_models_dir()) / "mianduoli" / "mianduoli.vtube.json"
            import hashlib
            import time
            vt = json.loads(base_vtube.read_text(encoding="utf-8"))
            vt["Name"] = NAME
            vt["ModelID"] = hashlib.md5(NAME.encode("utf-8")).hexdigest()
            fr = vt.setdefault("FileReferences", {})
            fr["Model"] = f"{NAME}.model3.json"
            fr["IdleAnimation"] = "idle.motion3.json"
            fr["IdleAnimationWhenTrackingLost"] = "idle.motion3.json"
            if "ModelSaveMetadata" in vt:
                vt["ModelSaveMetadata"]["TotalSaveCount"] = 1
            (vts_target / f"{NAME}.vtube.json").write_text(
                json.dumps(vt, ensure_ascii=False, indent=4), encoding="utf-8")
        make_idle_motions.install(vts_target)
        print("VTS (with motions):", vts_target)
    print("cmo3:", FINAL_CMO3)
    print("runtime:", FINAL_MODEL_DIR)


if __name__ == "__main__":
    main()