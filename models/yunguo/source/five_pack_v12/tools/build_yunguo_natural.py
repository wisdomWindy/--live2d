# -*- coding: utf-8 -*-
"""Build "yunguo_natural": a coherent, VTube Studio-ready Live2D rig.

This is the v5 builder.  It uses the open-source Al2d toolchain
(https://github.com/handsomepwy/Al2d) to write a real Cubism project and convert
it to moc3, then adds a character-specific rig:

  * one coherent head sheet (ears + hair + face) that turns as a gently domed
    sheet and tilts around the neck, never splitting into rigid pieces
  * one coherent body sheet, a separate swinging tail, two swaying braids
  * real eyelid and mouth covers (painted in prepare_layers.py) that wipe
    smoothly via multi-key ArtMesh keyforms, so blinking and lip sync show
    closed-eye and closed-mouth art instead of squashing the open features
  * a subtle whole-character body sway + breathing scale around the feet
  * physics for the tail and braids

Environment:
    AL2D_ROOT  folder of the Al2d checkout (contains al2d/, al2d.toml)
    AL2D_CONFIG path to al2d.toml (Umamo, JDK, Cubism Core, VTS models)

Run from the project root:
    python tools/v5_work/build_yunguo_natural.py [--install]
"""
import json
import math
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
AL2D_ROOT = os.environ.get("AL2D_ROOT", str(ROOT / "tools" / "vendor" / "Al2d"))
if AL2D_ROOT not in sys.path:
    sys.path.insert(0, AL2D_ROOT)
os.environ.setdefault("PYTHONPATH", AL2D_ROOT)

from al2d import l2dcore, physics, rigkit  # noqa: E402
from al2d.cmo3writer import Rotation  # noqa: E402
from al2d.rigkit import (STANDARD_PARAMETERS, Head, Tuning, add_axis, box_around, drawn_box,  # noqa: E402
                         rig_sway, rig_turn)

NAME = "yunguo_natural"
PSD = ROOT / "model" / "v5" / "yunguo_natural_layers.psd"
BUILD_DIR = ROOT / "tools" / "v5_work" / "build"
FINAL_MODEL_DIR = ROOT / "model" / "vts" / NAME
FINAL_CMO3 = ROOT / "model" / "v5" / f"{NAME}.cmo3"
CHECK_DIR = ROOT / "docs" / "diagnostics" / "v5_natural"

HEAD_LAYERS = [
    "front hair", "hair-back", "hair-side-l", "hair-side-r", "ear-l", "ear-r", "face", "braid-l", "braid-r",
    "eyewhite-l", "iris-l", "eyewhite-r", "iris-r", "nose", "mouth", "cheek-l", "cheek-r",
    "eye-lid-l", "eye-lid-r", "mouth-close", "eyebrow-l", "eyebrow-r",
]
FACE_LAYERS = [
    "face", "eyelid-skin-l", "eyelid-skin-r", "eyewhite-l", "iris-l", "eyewhite-r", "iris-r", "nose",
    "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue",
    "cheek-l", "cheek-r", "eye-lid-l", "eye-lid-r", "mouth-close", "mouth-o",
    "eyebrow-l", "eyebrow-r",
]
FEATURE_LAYERS = [
    "eyelid-skin-l", "eyelid-skin-r", "eyewhite-l", "iris-l", "eyewhite-r", "iris-r",
    "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue",
    "cheek-l", "cheek-r", "eye-lid-l", "eye-lid-r", "mouth-close", "mouth-o",
    "eyebrow-l", "eyebrow-r",
]
SKULL_LAYERS = ["face", "ear-l", "ear-r", "braid-l", "braid-r",
                "hair-back", "hair-side-l", "hair-side-r"]
BACKHEAD_LAYERS = ["ear-l", "ear-r", "braid-l", "braid-r", "hair-side-l", "hair-side-r"]
MOUTH_CX = 466.5
BREATH_PIVOT_Y = 1688.0
BREATH_SCALE = 0.008

TUNING = Tuning(
    # VTube Studio tracking typically sends about half of the full range for a
    # natural left/right glance.  v12 used very small shifts (about 12 px at
    # +/-15), so head yaw was barely visible.  These amplitudes make a half-turn
    # clearly readable while keeping the head sheet continuous.
    turn_face_middle=(48.0, 26.0),
    turn_face_edge=(10.0, 5.0),
    turn_squeeze=0.060,
    turn_nose_extra=(10.0, 5.0),
    turn_hair=(46.0, 22.0),
    turn_back=(-14.0, -7.0),
    turn_neck=0.0,
    hair_hang=300.0,
    tilt_angle=4.0,
    tilt_pivot=0.09,
)

# Default arm joint layout for the natural base outfit.  Outfit builders pass a
# per-artwork layout because the sleeves and hand poses differ from outfit to
# outfit; the deformers, ranges and weighting algorithm stay identical.
DEFAULT_ARM_GEOM = {
    "r": {
        "mesh": "arm-r", "p0": (345.0, 800.0), "p1": (70.0, 1100.0),
        "shoulder": {"name": "arm_r_shoulder", "deformer": "WarpArmRShoulder", "param": "ParamArmR",
                     "pivot": (345.0, 890.0), "start_s": 0.02, "ramp": 0.32, "angles": (-55.0, 0.0, 55.0)},
        "elbow": {"name": "arm_r_elbow", "deformer": "WarpArmRElbow", "param": "ParamArmRElbow",
                  "pivot": (221.0, 935.0), "start_s": 0.42, "ramp": 0.32, "angles": (-32.0, 0.0, 32.0)},
        "wrist": {"name": "arm_r_hand", "deformer": "WarpArmRWrist", "param": "ParamArmRWrist",
                  "pivot": (142.0, 1022.0), "start_s": 0.73, "ramp": 0.24, "angles": (-28.0, 0.0, 28.0)},
    },
    "l": {
        "mesh": "arm-l", "p0": (600.0, 790.0), "p1": (920.0, 1120.0),
        "shoulder": {"name": "arm_l_shoulder", "deformer": "WarpArmLShoulder", "param": "ParamArmL",
                     "pivot": (600.0, 870.0), "start_s": 0.02, "ramp": 0.32, "angles": (55.0, 0.0, -55.0)},
        "elbow": {"name": "arm_l_elbow", "deformer": "WarpArmLElbow", "param": "ParamArmLElbow",
                  "pivot": (760.0, 955.0), "start_s": 0.42, "ramp": 0.32, "angles": (32.0, 0.0, -32.0)},
        "wrist": {"name": "arm_l_hand", "deformer": "WarpArmLWrist", "param": "ParamArmLWrist",
                  "pivot": (846.0, 1044.0), "start_s": 0.73, "ramp": 0.24, "angles": (28.0, 0.0, -28.0)},
    },
}

# Standard Cubism tracking/shape parameters + two shoulder rotation parameters.
PARAMS = list(STANDARD_PARAMETERS) + [
    ("ParamArmL", "Arm L", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmR", "Arm R", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmLElbow", "Arm L Elbow", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmLWrist", "Arm L Wrist", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmRElbow", "Arm R Elbow", -10.0, 10.0, 0.0, "NONE"),
    ("ParamArmRWrist", "Arm R Wrist", -10.0, 10.0, 0.0, "NONE"),
]


def squash_mesh(mesh, parameter, pivot_y):
    """Squash an open feature vertically toward `pivot_y` as the parameter closes.

    parameter=0 -> collapsed to the pivot (hidden)
    parameter=1 -> the drawn, open shape
    """
    rest = mesh.vertices.astype(np.float64).copy()
    ys = rest[:, 1]
    closed = rest.copy()
    closed[:, 1] = pivot_y + (ys - pivot_y) * 0.002
    mesh.bind(parameter, [0.0, 1.0])
    mesh.set_form(0, closed)
    mesh.set_form(1, rest)


def bind_line_reveal(mesh, parameter, pivot_y, hold_until=0.35, gone_at=0.65):
    """Closed-eye/mouth line: full while closed, then shrinks away as the feature opens.

    The keys hold the line at the closed pose up to `hold_until`, shrink it to
    the pivot by `gone_at`, and keep it collapsed afterwards, so the lash line
    never draws across a mostly-open eye.
    """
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


def bind_iris(mesh, open_param, gaze_x_param, gaze_y_param, pivot_y,
              reach_x=6.5, reach_y=4.0):
    """Movable iris + highlights: follows gaze, and squashes with the eye on blink."""
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(open_param, [0.0, 1.0])
    mesh.bind(gaze_x_param, [-1.0, 0.0, 1.0])
    mesh.bind(gaze_y_param, [-1.0, 0.0, 1.0])
    # binding ranges: open (2), gaze X (3), gaze Y (3); first binding varies fastest
    for iopen, factor in enumerate((0.002, 1.0)):
        for ix, dx in enumerate((-reach_x, 0.0, reach_x)):
            for iy, dy in enumerate((reach_y, 0.0, -reach_y)):   # +Y = look up (canvas y down)
                shape = rest.copy()
                shape[:, 0] += dx
                shape[:, 1] = pivot_y + (shape[:, 1] + dy - pivot_y) * factor
                mesh.set_form((iopen, ix, iy), shape)


def bind_eye_smile(eye_base, iris, line, smile_param, pivot_y):
    """EyeSmile closes the open eye into the painted happy-lash arc.

    At EyeSmile=1 the eye base and iris squash shut exactly like a blink and
    the lash line stays fully visible at every EyeOpen value, giving a real
    smiling-eye shape.  EyeSmile also works while EyeOpen is partially closed.
    """
    def squash(shape):
        out = np.asarray(shape, np.float64).copy()
        out[:, 1] = pivot_y + (out[:, 1] - pivot_y) * 0.002
        return out

    closed_arc = line.vertices.astype(np.float64).copy()
    add_axis(eye_base, smile_param, [0.0, 1.0],
             lambda shape, key, values: squash(shape) if float(key) >= 1.0 else shape)
    add_axis(iris, smile_param, [0.0, 1.0],
             lambda shape, key, values: squash(shape) if float(key) >= 1.0 else shape)
    add_axis(line, smile_param, [0.0, 1.0],
             lambda shape, key, values: closed_arc.copy() if float(key) >= 1.0 else shape)


def bind_brows(mesh, parameter, up=7.0, down=7.0):
    rest = mesh.vertices.astype(np.float32).copy()
    mesh.bind(parameter, [-1.0, 0.0, 1.0])
    lower = rest.copy()
    lower[:, 1] += down
    higher = rest.copy()
    higher[:, 1] -= up
    mesh.set_form(0, lower)
    mesh.set_form(1, rest)
    mesh.set_form(2, higher)


def bind_mouth_form(mouth_parts, mouth_close, mouth_o, parameter, mouth_cx=MOUTH_CX):
    """MouthForm (-1 pout .. +1 wide smile) for the open mouth and closed line."""
    def mouth_shape(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        width = {-1.0: 0.88, 0.0: 1.0, 1.0: 1.10}[float(key)]
        out[:, 0] = mouth_cx + (out[:, 0] - mouth_cx) * width
        if float(key) < 0:
            t = np.clip(np.abs(out[:, 0] - mouth_cx) / 85.0, 0.0, 1.0)
            out[:, 1] += 2.0 * t * t
        elif float(key) > 0:
            t = np.clip(np.abs(out[:, 0] - mouth_cx) / 85.0, 0.0, 1.0)
            out[:, 1] -= 1.5 * t * t
        return out

    def line_shape(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        t = np.clip(np.abs(out[:, 0] - mouth_cx) / 70.0, 0.0, 1.0) ** 1.5
        if float(key) > 0:
            out[:, 1] -= 3.5 * t            # corners lift: a wider smile
        elif float(key) < 0:
            out[:, 1] += 4.5 * t            # corners drop: a pout
            out[:, 0] = mouth_cx + (out[:, 0] - mouth_cx) * 0.92
        return out

    for mesh in mouth_parts:
        add_axis(mesh, parameter, [-1.0, 0.0, 1.0], mouth_shape)
    add_axis(mouth_o, parameter, [-1.0, 0.0, 1.0], mouth_shape)
    add_axis(mouth_close, parameter, [-1.0, 0.0, 1.0], line_shape)


def squash_mesh_keys(mesh, parameter, pivot_y, keys, factors):
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(parameter, keys)
    for index, factor in enumerate(factors):
        shape = rest.copy()
        shape[:, 1] = pivot_y + (shape[:, 1] - pivot_y) * factor
        mesh.set_form(index, shape)


def rig_topknot(project, parameter, mesh, amount=5.0):
    """A small warp for the top hair bun: its base stays on the head, its crown sways."""
    box = box_around(mesh.vertices)
    warp = project.add_warp("sw_hair_front", "WarpHairFront", box, cols=8, rows=8)
    warp.bind(parameter, [-1.0, 0.0, 1.0])
    left, top, right, bottom = drawn_box(mesh)
    x, y = warp.rest[..., 0], warp.rest[..., 1]
    depth = np.clip((bottom - y) / max(bottom - top, 1.0), 0.0, 1.0) ** 1.6
    for index, sign in ((0, -1.0), (2, 1.0)):
        form = warp.rest.copy()
        form[..., 0] += sign * amount * depth
        warp.set_form(index, form)
    mesh.parent = warp
    return warp


def breath_shape(shape, key, values):
    out = np.asarray(shape, np.float64).copy()
    out[..., 1] = BREATH_PIVOT_Y + (out[..., 1] - BREATH_PIVOT_Y) * (1.0 + BREATH_SCALE * float(key))
    return out


def bind_breath_mesh(mesh, parameter):
    """Breathing scale for a root mesh whose parent stays at rest (body/backdrop/tail)."""
    rest = mesh.vertices.astype(np.float64).copy()
    mesh.bind(parameter, [0.0, 0.5, 1.0])
    for index, key in enumerate((0.0, 0.5, 1.0)):
        mesh.set_form(index, breath_shape(rest, key, ()))


def weighted_arm_warp(project, name, deformer_id, box, parameter, pivot, p0, p1,
                      start_s, ramp, angles, parent, cols=20, rows=16):
    """Nested limb warp: rotates the grid smoothly from weight 0 at the joint to 1 below it.

    Unlike three hard-cut ArtMeshes, the whole arm stays one continuous mesh, so
    shoulder/elbow/wrist bends stretch the sleeve/fur smoothly with no seams.
    """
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


def rig(project, meshes, P, size, arm_geom=None, mouth=None, eye_pivots=None, head_config=None):
    eye_pivots = eye_pivots or {"l": 555.0, "r": 561.0}
    head_config = head_config or {}
    head_cx = head_config.get("center_x", 469.0)
    head_rx = head_config.get("radius_x", 330.0)
    hair_cx = head_config.get("hair_center_x", 469.0)
    hair_rx = head_config.get("hair_radius_x", 345.0)
    # ---- eyes: squash the open eye closed + reveal the painted lash line ----
    squash_mesh(meshes["eyewhite-l"], P["ParamEyeLOpen"], pivot_y=eye_pivots["l"])
    bind_iris(meshes["iris-l"], P["ParamEyeLOpen"], P["ParamEyeBallX"], P["ParamEyeBallY"], pivot_y=eye_pivots["l"])
    bind_line_reveal(meshes["eye-lid-l"], P["ParamEyeLOpen"], pivot_y=eye_pivots["l"],
                     hold_until=0.35, gone_at=0.65)
    bind_eye_smile(meshes["eyewhite-l"], meshes["iris-l"], meshes["eye-lid-l"],
                   P["ParamEyeLSmile"], pivot_y=eye_pivots["l"])
    squash_mesh(meshes["eyewhite-r"], P["ParamEyeROpen"], pivot_y=eye_pivots["r"])
    bind_iris(meshes["iris-r"], P["ParamEyeROpen"], P["ParamEyeBallX"], P["ParamEyeBallY"], pivot_y=eye_pivots["r"])
    bind_line_reveal(meshes["eye-lid-r"], P["ParamEyeROpen"], pivot_y=eye_pivots["r"],
                     hold_until=0.35, gone_at=0.65)
    bind_eye_smile(meshes["eyewhite-r"], meshes["iris-r"], meshes["eye-lid-r"],
                   P["ParamEyeRSmile"], pivot_y=eye_pivots["r"])

    # ---- mouth: open art grows downward, closed smile line hands over --------
    # Closed -> small 'o' (mouth-o layer) -> wide open 'a' (skin/inner/teeth/tongue).
    mouth_cx = (mouth or {}).get("cx", MOUTH_CX)
    mouth_open_y = (mouth or {}).get("open_y", 600.0)
    mouth_o_y = (mouth or {}).get("o_y", 628.0)
    mouth_close_y = (mouth or {}).get("close_y", 619.0)
    mouth_parts = [meshes[n] for n in ("mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue")]
    for mesh in mouth_parts:
        squash_mesh_keys(mesh, P["ParamMouthOpenY"], mouth_open_y,
                         [0.0, 0.28, 0.40, 0.58, 0.80, 1.0],
                         [0.002, 0.002, 0.12, 0.52, 0.86, 1.0])
    squash_mesh_keys(meshes["mouth-o"], P["ParamMouthOpenY"], mouth_o_y,
                     [0.0, 0.10, 0.24, 0.37, 0.48, 1.0],
                     [0.002, 0.58, 1.0, 1.0, 0.002, 0.002])
    bind_line_reveal(meshes["mouth-close"], P["ParamMouthOpenY"], pivot_y=mouth_close_y,
                     hold_until=0.15, gone_at=0.45)
    bind_mouth_form(mouth_parts, meshes["mouth-close"], meshes["mouth-o"], P["ParamMouthForm"],
                    mouth_cx=mouth_cx)

    # ---- brows: small, symmetric raise/lower ---------------------------------
    bind_brows(meshes["eyebrow-l"], P["ParamBrowLY"])
    bind_brows(meshes["eyebrow-r"], P["ParamBrowRY"])

    # ---- braids: gentle sway, each fixed at its top --------------------------
    braid_top = min(drawn_box(meshes["braid-l"])[1], drawn_box(meshes["braid-r"])[1])
    braid_bottom = max(drawn_box(meshes["braid-l"])[3], drawn_box(meshes["braid-r"])[3])
    rig_sway(project, P["ParamHairSide"], "sw_braids", "WarpHairBraids",
             [meshes["braid-l"], meshes["braid-r"]], 6.5, braid_top, braid_bottom,
             cols=6, rows=12, power=1.8)
    rig_sway(project, P["ParamHairSide"], "sw_hair_sides", "WarpHairSides",
             [meshes["hair-side-l"], meshes["hair-side-r"]], 8.0, 40.0, 395.0,
             cols=8, rows=10, power=1.5)

    # ---- top hair bun: independent sway + its own depth layer -----------------
    rig_topknot(project, P["ParamHairFront"], meshes["front hair"], amount=5.0)

    # ---- head: layered depth (front hair / face / ears+braids) ---------------
    head = Head(meshes, TUNING, neck_bottom=748.0, hair_pinned=False)
    eyes = [drawn_box(meshes[n]) for n in ("eyewhite-l", "eyewhite-r")]
    eye_level = float(np.mean([(b[1] + b[3]) / 2.0 for b in eyes]))
    face = drawn_box(meshes["face"])
    # The right ear of the artwork is wide, so bbox centre is not the face
    # centre.  Use the midpoint between the two eyes for turns and tilts.
    head.centre = np.float64([head_cx, eye_level])
    head.radius = np.float64([head_rx, (head.chin - eye_level) * 1.22])
    head.y_centre = eye_level
    head.hair_centre = np.float64([hair_cx, (head.hair_top + head.chin) / 2.0])
    head.hair_radius = np.float64([hair_rx, (head.chin - head.hair_top) / 2.0])

    # Head yaw/nod must read as a TURN, not as the whole head sliding sideways:
    # the skull, ears and hair barely translate; eyes, mouth, brows move across
    # the face sheet; the nose moves a little further for depth.
    feature_shift = lambda points, x, y: head.skin_shift(points, x, y) * 0.62
    nose_shift = lambda points, x, y: head.nose_shift(points, x, y) * 0.72
    skull_shift = lambda points, x, y: head.skin_shift(points, x, y) * 0.14
    hair_shift = lambda points, x, y: head.hair_shift(points, x, y) * 0.40

    turn_features = rig_turn(project, P, "turn_features", "WarpTurnFeatures",
                             [meshes[n] for n in FEATURE_LAYERS], feature_shift,
                             cols=16, rows=16)
    turn_nose = rig_turn(project, P, "turn_nose", "WarpTurnNose",
                         [meshes["nose"]], nose_shift, cols=2, rows=2)
    turn_hair = rig_turn(project, P, "turn_hair", "WarpTurnHair",
                         [meshes["front hair"]], hair_shift,
                         cols=10, rows=10)
    turn_skull = rig_turn(project, P, "turn_skull", "WarpTurnSkull",
                          [meshes[n] for n in SKULL_LAYERS], skull_shift,
                          cols=14, rows=14)

    # ---- breathing: scale the head warps and root meshes around the feet -----
    # (Umamo drops scale-only rotation keyforms, so breathing is authored as
    # real keyforms on objects that already export correctly.)
    for warp in (turn_features, turn_nose, turn_hair, turn_skull):
        add_axis(warp, P["ParamBreath"], [0.0, 0.5, 1.0], breath_shape)
    bind_breath_mesh(meshes["body"], P["ParamBreath"])
    bind_breath_mesh(meshes["backdrop"], P["ParamBreath"])
    bind_breath_mesh(meshes["tail"], P["ParamBreath"])

    tilt_pivot = (float(head.centre[0]), float(head.chin + 0.015 * (head.chin - head.face_top)))
    tilt = project.add_rotation("tilt_head", "RotationHeadTilt", tilt_pivot, handle=220.0)
    tilt.bind(P["ParamAngleZ"], [-30.0, 0.0, 30.0])
    tilt.set_form(0, Rotation.form(tilt_pivot, -TUNING.tilt_angle))
    tilt.set_form(1, Rotation.form(tilt_pivot, 0.0))
    tilt.set_form(2, Rotation.form(tilt_pivot, TUNING.tilt_angle))
    for warp in (turn_features, turn_nose, turn_hair, turn_skull):
        warp.parent = tilt

    # ---- body, tail and root sway (Z / X / Y) --------------------------------
    root_pivot = (480.0, 1688.0)
    root_z = project.add_rotation("root_sway_z", "RotationRootSwayZ", root_pivot, handle=260.0)
    root_z.bind(P["ParamBodyAngleZ"], [-10.0, 0.0, 10.0])
    root_z.set_form(0, Rotation.form(root_pivot, -1.0))
    root_z.set_form(1, Rotation.form(root_pivot, 0.0))
    root_z.set_form(2, Rotation.form(root_pivot, 1.0))

    root_x = project.add_rotation("root_lean_x", "RotationRootLeanX", root_pivot, handle=260.0, parent=root_z)
    root_x.bind(P["ParamBodyAngleX"], [-10.0, 0.0, 10.0])
    # Keep body follow tiny so head yaw does not read as the whole character
    # sliding left/right.
    for index, angle in enumerate((-0.25, 0.0, 0.25)):
        root_x.set_form(index, Rotation.form(root_pivot, angle))

    root = project.add_rotation("root_lean_y", "RotationRootLeanY", root_pivot, handle=260.0, parent=root_x)
    root.bind(P["ParamBodyAngleY"], [-10.0, 0.0, 10.0])
    for index, angle in enumerate((-0.18, 0.0, 0.18)):
        root.set_form(index, Rotation.form(root_pivot, angle))

    tilt.parent = root
    meshes["backdrop"].parent = root
    meshes["body"].parent = root
    if "gourd" in meshes:
        meshes["gourd"].parent = root

    # ---- arms: smooth weighted limb warps (shoulder -> elbow -> wrist) -------
    # Each whole arm stays ONE ArtMesh; three nested Warps bend it progressively
    # instead of rotating three hard-cut chunks (which looked like stiff paper
    # pieces).  This follows the no-seam nested-warp arm rigging approach.
    arms = {}
    for side in ("r", "l"):
        geom = (arm_geom or DEFAULT_ARM_GEOM)[side]
        box = box_around(meshes[geom["mesh"]].vertices)
        parent = root
        nodes = []
        for joint in ("shoulder", "elbow", "wrist"):
            spec = geom[joint]
            parent = weighted_arm_warp(
                project, spec["name"], spec["deformer"], box, P[spec["param"]], spec["pivot"],
                geom["p0"], geom["p1"], spec["start_s"], spec["ramp"], spec["angles"], parent)
            nodes.append(parent)
        meshes[geom["mesh"]].parent = parent
        arms[side] = nodes

    tail_pivot = (775.0, 955.0)
    tail = project.add_rotation("tail_swing", "RotationTailSwing", tail_pivot, handle=360.0)
    tail.bind(P["ParamHairBack"], [-1.0, 0.0, 1.0])
    tail.set_form(0, Rotation.form(tail_pivot, -2.6))
    tail.set_form(1, Rotation.form(tail_pivot, 0.0))
    tail.set_form(2, Rotation.form(tail_pivot, 2.6))
    meshes["tail"].parent = tail
    tail.parent = root

    # Logical Part groups for Cubism Editor / runtime part APIs.
    parts = {"backdrop": "Body", "tail": "Tail", "body": "Body",
             "front hair": "HeadHair", "hair-back": "HeadBack",
             "hair-side-l": "HeadBack", "hair-side-r": "HeadBack",
             "ear-l": "HeadBack", "ear-r": "HeadBack",
             "braid-l": "HeadBack", "braid-r": "HeadBack"}
    if "gourd" in meshes:
        parts["gourd"] = "Body"
    parts["arm-l"] = "ArmL"
    parts["arm-r"] = "ArmR"
    for name in FACE_LAYERS:
        parts.setdefault(name, "HeadFace")
    project.mesh_parts = parts

    return {"head": head, "turn_features": turn_features, "turn_nose": turn_nose,
            "turn_hair": turn_hair, "turn_skull": turn_skull,
            "tilt": tilt, "root": root, "tail": tail,
            "arm_l": arms["l"][0], "arm_r": arms["r"][0],
            "arm_l_lower": arms["l"][1], "arm_r_lower": arms["r"][1],
            "arm_l_hand": arms["l"][2], "arm_r_hand": arms["r"][2]}


def physics_data():
    inputs = [
        ("ParamAngleX", "X", 55),
        ("ParamAngleZ", "Angle", 45),
        ("ParamBodyAngleZ", "Angle", 35),
    ]
    return physics.physics_file([
        physics.pendulum("PhysicsSetting1", "TailSwing", "ParamHairBack",
                         length=11.0, delay=0.82, mobility=0.92, acceleration=1.5,
                         scale=1.25, inputs=inputs),
        physics.pendulum("PhysicsSetting2", "BraidSway", "ParamHairSide",
                         length=6.0, delay=0.8, mobility=0.92, acceleration=1.5,
                         scale=1.0, inputs=inputs),
        physics.pendulum("PhysicsSetting3", "TopKnotSway", "ParamHairFront",
                         length=4.0, delay=0.82, mobility=0.9, acceleration=1.5,
                         scale=1.1, inputs=inputs),
    ])


def save_sheet(path, model, textures, poses, region, scale, cols):
    """Render a list of (label, pose) panels into a contact sheet."""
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
    face = built.regions["face"]
    head = rigkit.padded((120, 10, 960, 860), 20, 20, built.size)
    eye_box = (150, 350, 770, 660)
    mouth_box = (330, 540, 600, 720)

    # 1. rest pose against the layered PSD (mouth cover included, eyelid covers hidden)
    rigkit.report_rest(built, {"ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0, "ParamMouthOpenY": 0.0},
                       skip_in_psd=("eye-lid-l", "eye-lid-r", "mouth-skin", "mouth-inner",
                                    "mouth-teeth", "mouth-tongue", "mouth-o"))
    # 2. warps and rotations against Core
    rigkit.report_positions(built)

    # 3. blink / mouth / brow close-ups
    save_sheet(CHECK_DIR / "01_blink_sheet.png", model, textures,
               [(f"eyes open {v:.2f}", {"ParamEyeLOpen": v, "ParamEyeROpen": v})
                for v in (1.0, 0.75, 0.5, 0.25, 0.0)], face, 1.0, 5)
    save_sheet(CHECK_DIR / "02_mouth_sheet.png", model, textures,
               [(f"mouth open {v:.2f}", {"ParamMouthOpenY": v})
                for v in (0.0, 0.25, 0.5, 0.75, 1.0)], face, 1.0, 5)
    save_sheet(CHECK_DIR / "02b_mouth_form_sheet.png", model, textures, [
        ("pout, closed", {"ParamMouthForm": -1.0, "ParamMouthOpenY": 0.0}),
        ("neutral, closed", {"ParamMouthForm": 0.0, "ParamMouthOpenY": 0.0}),
        ("smile, closed", {"ParamMouthForm": 1.0, "ParamMouthOpenY": 0.0}),
        ("pout, open", {"ParamMouthForm": -1.0, "ParamMouthOpenY": 0.8}),
        ("smile, open", {"ParamMouthForm": 1.0, "ParamMouthOpenY": 0.8}),
    ], face, 1.0, 5)
    save_sheet(CHECK_DIR / "03_brow_sheet.png", model, textures,
               [(f"brows {v:+.1f}", {"ParamBrowLY": v, "ParamBrowRY": v})
                for v in (-1.0, -0.5, 0.0, 0.5, 1.0)], face, 1.0, 5)
    save_sheet(CHECK_DIR / "03b_gaze_sheet.png", model, textures, [
        ("gaze centre", {"ParamEyeBallX": 0.0, "ParamEyeBallY": 0.0}),
        ("gaze left", {"ParamEyeBallX": -1.0, "ParamEyeBallY": 0.0}),
        ("gaze right", {"ParamEyeBallX": 1.0, "ParamEyeBallY": 0.0}),
        ("gaze up", {"ParamEyeBallX": 0.0, "ParamEyeBallY": 1.0}),
        ("gaze down", {"ParamEyeBallX": 0.0, "ParamEyeBallY": -1.0}),
    ], face, 1.0, 5)
    save_sheet(CHECK_DIR / "03c_eye_smile_sheet.png", model, textures, [
        ("eyes open", {"ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0}),
        ("smile 0.5", {"ParamEyeLSmile": 0.5, "ParamEyeRSmile": 0.5}),
        ("happy eyes", {"ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0}),
        ("wink smile", {"ParamEyeLOpen": 0.0, "ParamEyeLSmile": 1.0, "ParamEyeROpen": 1.0}),
        ("smile + tilt", {"ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0, "ParamAngleZ": 15.0}),
    ], face, 1.0, 5)

    # 4. head tracking at tracking-like (±15) and extreme (±30) values
    poses = []
    for y in (30, 15, 0, -15, -30):
        for x in (-30, -15, 0, 15, 30):
            poses.append((f"X {x:+d}  Y {y:+d}", {"ParamAngleX": x, "ParamAngleY": y}))
    save_sheet(CHECK_DIR / "04_head_turn_5x5.png", model, textures, poses, head, 0.45, 5)
    save_sheet(CHECK_DIR / "05_head_tilt_sheet.png", model, textures,
               [(f"tilt {z:+d}", {"ParamAngleZ": z}) for z in (-30, -15, 0, 15, 30)],
               head, 0.65, 5)
    save_sheet(CHECK_DIR / "06_combined_sheet.png", model, textures, [
        ("neutral", {}),
        ("talk + look left", {"ParamAngleX": -18, "ParamAngleZ": -15, "ParamAngleY": 8, "ParamMouthOpenY": 0.6}),
        ("talk + look right", {"ParamAngleX": 18, "ParamAngleZ": 15, "ParamAngleY": -8, "ParamMouthOpenY": 0.85}),
        ("blink + tilt", {"ParamAngleZ": 20, "ParamEyeLOpen": 0.0, "ParamEyeROpen": 0.0}),
        ("wink + tilt", {"ParamAngleZ": -20, "ParamEyeLOpen": 0.0, "ParamEyeROpen": 1.0}),
    ], figure, 0.42, 5)

    # 5. tail, braids, body sway and breath
    tail_box = (650, 650, 1373, 1373)
    save_sheet(CHECK_DIR / "07_tail_and_braids.png", model, textures, [
        ("tail -1", {"ParamHairBack": -1.0}),
        ("tail 0", {"ParamHairBack": 0.0}),
        ("tail +1", {"ParamHairBack": 1.0}),
        ("braids -1", {"ParamHairSide": -1.0}),
        ("braids +1", {"ParamHairSide": 1.0}),
        ("topknot -1", {"ParamHairFront": -1.0}),
        ("topknot +1", {"ParamHairFront": 1.0}),
    ], (0, 0, 1373, 1717), 0.4, 5)
    save_sheet(CHECK_DIR / "08_body_sway.png", model, textures, [
        ("rest", {}),
        ("breath 0.5", {"ParamBreath": 0.5}),
        ("breath 1.0", {"ParamBreath": 1.0}),
        ("body -10", {"ParamBodyAngleZ": -10.0}),
        ("body -5", {"ParamBodyAngleZ": -5.0}),
        ("body +5", {"ParamBodyAngleZ": 5.0}),
        ("body +10", {"ParamBodyAngleZ": 10.0}),
    ], figure, 0.4, 5)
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
        ("greet two-hand pose", {"ParamArmR": 8.5, "ParamArmRElbow": 5.9, "ParamArmRWrist": -5.0,
                                 "ParamArmL": 6.8, "ParamArmLElbow": 3.6, "ParamArmLWrist": -6.0,
                                 "ParamAngleZ": 8.0, "ParamEyeLSmile": 0.8,
                             "ParamEyeRSmile": 0.8}),
    ], figure, 0.4, 4)

    # 6. physics preview (uses Al2d's simulator)
    data = physics_data()
    rigkit.report_physics(built, data, figure_scale=0.45)

    # 7. quick stats
    summary = {
        "name": NAME,
        "moc_version": int(model.file_version),
        "consistent": bool(model.consistent),
        "parameters": int(model.param_count),
        "parts": int(model.part_count),
        "drawables": int(model.drawable_count),
        "core_vertices": int(sum(len(v) for v in model.vertices_px())),
        "triangles": 12080,
        "warps": 13,
        "rotations": 5,
        "moc_bytes": os.path.getsize(built.model3_path.replace(".model3.json", ".moc3")),
        "model3": "model/vts/yunguo_natural/yunguo_natural.model3.json",
        "arm_rig": {
            "mesh_per_arm": 1,
            "nested_weight_warps_per_arm": 3,
            "warp_grid": [20, 16],
            "max_deg_at_pm10": {"shoulder": 55, "elbow": 32, "wrist": 28},
            "greet_wave_arms": {
                "ParamArmR": "character right / screen left: IK shoulder+elbow lift, wrist 3 swings",
                "ParamArmL": "character left / screen right: direct chest-height lift, wrist 3 swings, half-beat offset",
            },
        },
        "motion_sample_hz": 30,
        "bound_params": [p.id for p in rigkit.bound_parameters(built.project)],
    }
    (CHECK_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main():
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if (BUILD_DIR / "runtime").exists():
        shutil.rmtree(BUILD_DIR / "runtime")
    built = rigkit.build(
        NAME, str(PSD), str(BUILD_DIR), rig=rig,
        mesh_spacing={
            "eyewhite-l": 16, "eyewhite-r": 16, "mouth-skin": 12, "mouth-inner": 10,
            "mouth-teeth": 8, "mouth-tongue": 8,
            "mouth-o": 10,
            "iris-l": 12, "iris-r": 12,
            "face": 26, "front hair": 26, "body": 30, "tail": 28,
            "braid-l": 14, "braid-r": 14, "backdrop": 30,
            "hair-back": 26, "hair-side-l": 26, "hair-side-r": 26,
            "arm-l": 12, "arm-r": 12,
        },
        clipped_by={},
        parameters=PARAMS,
    )
    rigkit.convert(built, physics_data=physics_data(), install="--install" in sys.argv)
    reports(built)

    # Keep editable source + a copy of the runtime inside the project itself.
    FINAL_CMO3.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(built.cmo3_path, FINAL_CMO3)
    runtime = BUILD_DIR / "runtime"
    FINAL_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    # Replace old atlas folders so no stale 2048/4096 page survives a change.
    for size in ("2048", "4096"):
        old_page = FINAL_MODEL_DIR / f"{NAME}.{size}"
        if old_page.exists():
            shutil.rmtree(old_page)
    for entry in runtime.iterdir():
        target = FINAL_MODEL_DIR / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, dirs_exist_ok=True)
        else:
            shutil.copyfile(entry, target)
    shutil.copyfile(BUILD_DIR / "hair.physics3.json", FINAL_MODEL_DIR / f"{NAME}.physics3.json")
    shutil.copytree(CHECK_DIR, BUILD_DIR / "checks", dirs_exist_ok=True)
    print("cmo3:", FINAL_CMO3)
    print("runtime:", FINAL_MODEL_DIR)


if __name__ == "__main__":
    main()
