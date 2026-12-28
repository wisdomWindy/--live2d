# -*- coding: utf-8 -*-
"""Add VTube Studio expressions and motions that only use parameters the v5
natural model actually rigs.

Usage:
    python tools/v5_work/add_vts_assets.py [model_dir]
"""
import json
import sys
import copy
from pathlib import Path
from arm_ik import bake_greet as _bake_greet

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = ROOT / "model" / "vts" / "yunguo_natural"


def seg(keys):
    out = [float(keys[0][0]), float(keys[0][1])]
    for t, v in keys[1:]:
        out += [0.0, float(t), float(v)]
    return out


def motion(duration, loop, curves):
    return {
        "Version": 3,
        "Meta": {
            "Duration": float(duration),
            "Fps": 30.0,
            "Loop": bool(loop),
            "AreBeziersRestricted": True,
            "CurveCount": len(curves),
            "TotalSegmentCount": sum(len(k) - 1 for _, k in curves),
            "TotalPointCount": sum(len(k) for _, k in curves),
            "UserDataCount": 0,
            "TotalUserDataSize": 0,
        },
        "Curves": [
            {"Target": "Parameter", "Id": pid, "Segments": seg(keys)}
            for pid, keys in curves
        ],
    }


EXPRESSIONS = {
    "smile": [
        {"Id": "ParamEyeLOpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.38, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.38, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.35, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.6, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.35, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.35, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": 7.0, "Blend": "Overwrite"},
    ],
    "happy": [
        {"Id": "ParamEyeLOpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.45, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.8, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": 7.0, "Blend": "Overwrite"},
    ],
    "wink": [
        {"Id": "ParamEyeLOpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.3, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.25, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.5, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": -8.0, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.25, "Blend": "Overwrite"},
    ],
    "surprised": [
        {"Id": "ParamEyeLOpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": -0.2, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.9, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.9, "Blend": "Overwrite"},
        {"Id": "ParamAngleY", "Value": 6.0, "Blend": "Overwrite"},
        {"Id": "ParamBreath", "Value": 0.5, "Blend": "Overwrite"},
    ],
    "blink": [
        {"Id": "ParamEyeLOpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.0, "Blend": "Overwrite"},
    ],
    "shy": [
        {"Id": "ParamEyeLOpen", "Value": 0.42, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.42, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.3, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.3, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": 10.0, "Blend": "Overwrite"},
        {"Id": "ParamAngleY", "Value": -4.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.2, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.25, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.25, "Blend": "Overwrite"},
    ],
    "sleepy": [
        {"Id": "ParamEyeLOpen", "Value": 0.12, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.12, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": -0.4, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": -0.4, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": 13.0, "Blend": "Overwrite"},
        {"Id": "ParamAngleY", "Value": -8.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.12, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": -0.1, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBreath", "Value": 0.5, "Blend": "Overwrite"},
    ],
    "pout": [
        {"Id": "ParamEyeLOpen", "Value": 0.78, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.78, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": -0.55, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": -0.55, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": -5.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.1, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": -0.8, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.0, "Blend": "Overwrite"},
    ],
    "neutral": [
        {"Id": "ParamEyeLOpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeLSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeRSmile", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamAngleX", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamAngleY", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBodyAngleZ", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamBreath", "Value": 0.0, "Blend": "Overwrite"},
    ],
}

_GREET_IK = _bake_greet()
_GREET_S = [(t, v) for t, v in _GREET_IK["shoulder"] if t <= 3.2 + 1e-6]
_GREET_E = [(t, v) for t, v in _GREET_IK["elbow"] if t <= 3.2 + 1e-6]
_GREET_WRIST = [
    (0, 0), (0.55, 0), (0.78, 5.0), (1.03, -5.0), (1.28, 6.0),
    (1.53, -5.0), (1.78, 4.5), (2.03, -3.0), (2.30, -1.0), (2.75, 0), (3.2, 0),
]


MOTIONS = {
    "idle.motion3.json": motion(4.0, True, [
        ("ParamBreath", [(0, 0.0), (1.0, 0.55), (2.0, 1.0), (3.0, 0.55), (4.0, 0.0)]),
        ("ParamBodyAngleZ", [(0, 0), (1.0, 0.7), (2.0, 0), (3.0, -0.7), (4.0, 0)]),
        ("ParamAngleZ", [(0, 0), (1.0, 2.5), (2.0, 0), (3.0, -2.5), (4.0, 0)]),
        ("ParamAngleY", [(0, 0), (1.0, -1.5), (2.0, 0), (3.0, 1.5), (4.0, 0)]),
        ("ParamAngleX", [(0, 0), (1.0, 3.0), (2.0, 0), (3.0, -3.0), (4.0, 0)]),
        ("ParamBodyAngleX", [(0, 0), (1.0, 0.6), (2.0, 0), (3.0, -0.6), (4.0, 0)]),
        ("ParamEyeLOpen", [(0, 1), (2.85, 1), (2.95, 0.15), (3.05, 0.15), (3.15, 1), (4.0, 1)]),
        ("ParamEyeROpen", [(0, 1), (2.85, 1), (2.95, 0.15), (3.05, 0.15), (3.15, 1), (4.0, 1)]),
        ("ParamEyeBallX", [(0, 0), (0.6, 0.28), (1.5, 0.05), (2.4, -0.25), (3.2, 0.05), (4.0, 0)]),
        ("ParamEyeBallY", [(0, 0), (0.8, 0.12), (1.8, -0.08), (2.8, 0.1), (3.6, 0), (4.0, 0)]),
        ("ParamHairSide", [(0, 0), (1.0, 0.15), (2.0, 0), (3.0, -0.15), (4.0, 0)]),
        ("ParamArmL", [(0, 0), (1.0, 0.7), (2.0, 0), (3.0, -0.7), (4.0, 0)]),
        ("ParamArmR", [(0, 0), (1.0, -0.55), (2.0, 0), (3.0, 0.55), (4.0, 0)]),
        ("ParamArmLElbow", [(0, 0), (1.15, 0.45), (2.1, 0), (3.1, -0.45), (4.0, 0)]),
        ("ParamArmRElbow", [(0, 0), (1.15, -0.35), (2.1, 0), (3.1, 0.35), (4.0, 0)]),
        ("ParamArmLWrist", [(0, 0), (1.3, 0.65), (2.25, 0), (3.25, -0.65), (4.0, 0)]),
        ("ParamArmRWrist", [(0, 0), (1.3, -0.5), (2.25, 0), (3.25, 0.5), (4.0, 0)]),
    ]),
    "greet.motion3.json": motion(3.2, False, [
        ("ParamEyeLOpen", [(0, 1), (0.45, 0.0), (1.7, 0.0), (2.2, 1), (3.2, 1)]),
        ("ParamEyeROpen", [(0, 1), (0.45, 0.0), (1.7, 0.0), (2.2, 1), (3.2, 1)]),
        ("ParamMouthOpenY", [(0, 0), (0.4, 0.55), (1.2, 0.35), (2.0, 0.5), (2.5, 0.1), (3.2, 0)]),
        ("ParamAngleZ", [(0, 0), (0.4, 8), (1.5, 8), (2.1, -6), (2.7, 4), (3.2, 0)]),
        ("ParamAngleY", [(0, 0), (0.4, 5), (1.5, 4), (2.2, -3), (3.2, 0)]),
        ("ParamBodyAngleZ", [(0, 0), (0.5, 1.6), (1.6, 1.6), (2.3, -1.2), (3.2, 0)]),
        ("ParamBrowLY", [(0, 0), (0.4, 0.5), (1.8, 0.5), (2.4, 0), (3.2, 0)]),
        ("ParamBrowRY", [(0, 0), (0.4, 0.5), (1.8, 0.5), (2.4, 0), (3.2, 0)]),
        ("ParamHairSide", [(0, 0), (0.6, 0.35), (1.1, -0.25), (1.6, 0.2), (2.2, 0), (3.2, 0)]),
        ("ParamArmR", _GREET_S),
        ("ParamArmRElbow", _GREET_E),
        ("ParamArmRWrist", _GREET_WRIST),
        # 另一只手也参与挥手：抬到胸前，手臂在尾巴前方可见；手腕与右臂错半拍。
        ("ParamArmL", [(0, 0), (0.92, 6.8), (2.15, 6.65), (2.85, -0.25), (3.2, 0)]),
        ("ParamArmLElbow", [(0, 0), (0.92, 3.6), (2.15, 3.5), (2.85, -0.18), (3.2, 0)]),
        ("ParamArmLWrist", [(0, 0), (0.55, 0), (0.88, 0), (1.06, -5.5), (1.30, 5.5),
                            (1.55, -6.0), (1.80, 5.0), (2.05, -4.0), (2.35, 2.0),
                            (2.75, 0), (3.2, 0)]),
    ]),
    "nod.motion3.json": motion(1.8, False, [
        ("ParamAngleY", [(0, 0), (0.35, -11), (0.7, 3), (1.05, -9), (1.4, 1), (1.8, 0)]),
        ("ParamAngleZ", [(0, 0), (0.35, -2), (0.7, 0.5), (1.05, -1.5), (1.8, 0)]),
        ("ParamEyeLOpen", [(0, 1), (0.35, 0.2), (0.65, 0.9), (1.05, 0.25), (1.5, 1), (1.8, 1)]),
        ("ParamEyeROpen", [(0, 1), (0.35, 0.2), (0.65, 0.9), (1.05, 0.25), (1.5, 1), (1.8, 1)]),
        ("ParamMouthOpenY", [(0, 0), (0.4, 0.25), (0.9, 0.1), (1.8, 0)]),
    ]),
    "shake_head.motion3.json": motion(2.0, False, [
        ("ParamAngleZ", [(0, 0), (0.25, 12), (0.55, -12), (0.85, 10), (1.15, -9), (1.45, 6), (1.75, -3), (2.0, 0)]),
        ("ParamAngleX", [(0, 0), (0.25, -4), (0.55, 4), (0.85, -3), (1.15, 3), (1.45, -2), (2.0, 0)]),
        ("ParamHairSide", [(0, 0), (0.3, 0.6), (0.6, -0.6), (0.9, 0.5), (1.2, -0.45), (1.5, 0.3), (2.0, 0)]),
        ("ParamHairBack", [(0, 0), (0.3, 0.35), (0.65, -0.4), (1.0, 0.3), (1.4, -0.2), (2.0, 0)]),
        ("ParamBrowLY", [(0, 0), (0.3, -0.35), (1.6, -0.35), (2.0, 0)]),
        ("ParamBrowRY", [(0, 0), (0.3, -0.35), (1.6, -0.35), (2.0, 0)]),
        ("ParamMouthOpenY", [(0, 0), (0.3, 0.25), (1.5, 0.2), (2.0, 0)]),
    ]),
    "talk.motion3.json": motion(2.5, False, [
        ("ParamMouthOpenY", [(0, 0), (0.2, 0.55), (0.4, 0.1), (0.65, 0.85), (0.9, 0.2), (1.15, 0.65),
                             (1.4, 0.05), (1.65, 0.75), (1.9, 0.15), (2.15, 0.5), (2.5, 0)]),
        ("ParamEyeLOpen", [(0, 1), (0.65, 0.85), (0.8, 1), (1.65, 0.9), (1.8, 1), (2.5, 1)]),
        ("ParamEyeROpen", [(0, 1), (0.65, 0.85), (0.8, 1), (1.65, 0.9), (1.8, 1), (2.5, 1)]),
        ("ParamAngleZ", [(0, 0), (0.5, 4), (1.1, -3), (1.7, 3), (2.5, 0)]),
        ("ParamAngleX", [(0, 0), (0.6, 3), (1.3, -3), (2.0, 2), (2.5, 0)]),
        ("ParamBrowLY", [(0, 0), (0.4, 0.22), (1.2, -0.08), (2.5, 0)]),
        ("ParamBrowRY", [(0, 0), (0.4, 0.22), (1.2, -0.08), (2.5, 0)]),
        ("ParamHairSide", [(0, 0), (0.5, 0.15), (1.1, -0.12), (1.7, 0.1), (2.5, 0)]),
    ]),
    "look_around.motion3.json": motion(3.4, False, [
        ("ParamAngleX", [(0, 0), (0.45, -18), (1.25, -18), (1.9, 18), (2.7, 18), (3.4, 0)]),
        ("ParamAngleY", [(0, 0), (0.45, 3), (1.25, 3), (1.9, -3), (2.7, -3), (3.4, 0)]),
        ("ParamAngleZ", [(0, 0), (0.45, -5), (1.25, -4), (1.9, 5), (2.7, 4), (3.4, 0)]),
        ("ParamBrowLY", [(0, 0), (0.5, 0.35), (1.2, 0.2), (2.0, 0.35), (2.7, 0.2), (3.4, 0)]),
        ("ParamBrowRY", [(0, 0), (0.5, 0.35), (1.2, 0.2), (2.0, 0.35), (2.7, 0.2), (3.4, 0)]),
        ("ParamHairBack", [(0, 0), (0.7, 0.3), (1.2, -0.2), (2.1, -0.3), (3.4, 0)]),
    ]),
    "surprise.motion3.json": motion(2.2, False, [
        ("ParamBrowLY", [(0, 0), (0.2, 0.95), (1.2, 0.85), (1.8, 0.2), (2.2, 0)]),
        ("ParamBrowRY", [(0, 0), (0.2, 0.95), (1.2, 0.85), (1.8, 0.2), (2.2, 0)]),
        ("ParamEyeLOpen", [(0, 1), (0.2, 1), (0.55, 0.15), (0.75, 1), (2.2, 1)]),
        ("ParamEyeROpen", [(0, 1), (0.2, 1), (0.55, 0.15), (0.75, 1), (2.2, 1)]),
        ("ParamMouthOpenY", [(0, 0), (0.2, 0.95), (1.0, 0.8), (1.6, 0.35), (2.2, 0)]),
        ("ParamAngleY", [(0, 0), (0.2, 9), (0.6, 4), (1.2, 0), (2.2, 0)]),
        ("ParamBodyAngleZ", [(0, 0), (0.25, 1.8), (0.7, -1.2), (1.2, 0.6), (1.7, -0.3), (2.2, 0)]),
        ("ParamBreath", [(0, 0), (0.3, 1.0), (1.0, 0.35), (1.6, 0.7), (2.2, 0)]),
        ("ParamArmL", [(0, 0), (0.3, 4.5), (0.8, 1.0), (1.4, 0.5), (2.2, 0)]),
        ("ParamArmR", [(0, 0), (0.3, 4.5), (0.8, 1.0), (1.4, 0.5), (2.2, 0)]),
        ("ParamArmLElbow", [(0, 0), (0.3, 4.0), (0.8, 0.8), (1.4, 0.4), (2.2, 0)]),
        ("ParamArmRElbow", [(0, 0), (0.3, 4.0), (0.8, 0.8), (1.4, 0.4), (2.2, 0)]),
        ("ParamHairBack", [(0, 0), (0.25, 0.6), (0.7, -0.45), (1.1, 0.3), (1.6, -0.2), (2.2, 0)]),
    ]),
    "bounce.motion3.json": motion(3.0, True, [
        ("ParamBodyAngleZ", [(0, 0), (0.35, 2.2), (0.7, 0), (1.05, -2.2), (1.4, 0),
                             (1.75, 2.2), (2.1, 0), (2.45, -2.2), (2.8, 0), (3.0, 0)]),
        ("ParamBreath", [(0, 0.5), (0.35, 1.0), (0.7, 0.5), (1.05, 0.0), (1.4, 0.5),
                         (1.75, 1.0), (2.1, 0.5), (2.45, 0.0), (2.8, 0.5), (3.0, 0.5)]),
        ("ParamAngleZ", [(0, 0), (0.35, 6), (0.7, 0), (1.05, -6), (1.4, 0),
                         (1.75, 6), (2.1, 0), (2.45, -6), (2.8, 0), (3.0, 0)]),
        ("ParamAngleY", [(0, 0), (0.17, 3), (0.35, 0), (0.87, 3), (1.05, 0),
                         (1.57, 3), (1.75, 0), (2.27, 3), (2.45, 0), (3.0, 0)]),
        ("ParamMouthOpenY", [(0, 0.15), (0.35, 0.5), (0.7, 0.15), (1.05, 0.45), (1.4, 0.15),
                             (1.75, 0.5), (2.1, 0.15), (2.45, 0.45), (2.8, 0.15), (3.0, 0.15)]),
        ("ParamEyeLOpen", [(0, 1), (1.3, 1), (1.4, 0.1), (1.5, 1), (3.0, 1)]),
        ("ParamEyeROpen", [(0, 1), (1.3, 1), (1.4, 0.1), (1.5, 1), (3.0, 1)]),
        ("ParamHairSide", [(0, 0), (0.35, 0.35), (0.7, 0), (1.05, -0.35), (1.4, 0),
                           (1.75, 0.35), (2.1, 0), (2.45, -0.35), (2.8, 0), (3.0, 0)]),
        ("ParamHairBack", [(0, 0), (0.35, 0.25), (0.7, 0), (1.05, -0.25), (1.4, 0),
                           (1.75, 0.25), (2.1, 0), (2.45, -0.25), (2.8, 0), (3.0, 0)]),
        ("ParamArmL", [(0, 0), (0.35, 2.5), (0.7, 0), (1.05, -2.5), (1.4, 0),
                       (1.75, 2.5), (2.1, 0), (2.45, -2.5), (2.8, 0), (3.0, 0)]),
        ("ParamArmR", [(0, 0), (0.35, -2.5), (0.7, 0), (1.05, 2.5), (1.4, 0),
                       (1.75, -2.5), (2.1, 0), (2.45, 2.5), (2.8, 0), (3.0, 0)]),
        ("ParamArmLElbow", [(0, 0), (0.35, 2.0), (0.7, 0), (1.05, -2.0), (1.4, 0),
                            (1.75, 2.0), (2.1, 0), (2.45, -2.0), (2.8, 0), (3.0, 0)]),
        ("ParamArmRElbow", [(0, 0), (0.35, -2.0), (0.7, 0), (1.05, 2.0), (1.4, 0),
                            (1.75, -2.0), (2.1, 0), (2.45, 2.0), (2.8, 0), (3.0, 0)]),
    ]),
}


MOTION_GROUPS = {
    "Idle": ("idle.motion3.json", 0.4, 0.4),
    "Greet": ("greet.motion3.json", 0.25, 0.3),
    "Nod": ("nod.motion3.json", 0.2, 0.25),
    "ShakeHead": ("shake_head.motion3.json", 0.2, 0.25),
    "Talk": ("talk.motion3.json", 0.2, 0.25),
    "LookAround": ("look_around.motion3.json", 0.3, 0.3),
    "Surprise": ("surprise.motion3.json", 0.15, 0.25),
    "Bounce": ("bounce.motion3.json", 0.25, 0.3),
}


def _decode(segs):
    keys = [(segs[0], segs[1])]
    for i in range(3, len(segs), 3):
        keys.append((segs[i], segs[i + 1]))
    return keys


def _smooth_keys(keys, rate=12.0):
    """Resample linear keyframes with cosine/smoothstep easing at 12 Hz."""
    out = [keys[0]]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        n = max(1, int(round((t1 - t0) * rate)))
        for i in range(1, n + 1):
            u = i / n
            e = u * u * (3.0 - 2.0 * u)
            out.append((t0 + (t1 - t0) * u, v0 + (v1 - v0) * e))
    return out


def _eased_motion(data, rate=30.0):
    out = copy.deepcopy(data)
    curves = []
    for curve in out["Curves"]:
        keys = _smooth_keys(_decode(curve["Segments"]), rate)
        curve["Segments"] = seg(keys)
        curves.append(curve)
    out["Curves"] = curves
    out["Meta"]["TotalSegmentCount"] = sum(len(c["Segments"]) // 3 for c in curves)
    out["Meta"]["TotalPointCount"] = sum(len(c["Segments"]) // 3 + 1 for c in curves)
    return out


SMOOTH_MOTIONS = {name: _eased_motion(data) for name, data in MOTIONS.items()}


def install(model_dir=DEFAULT_DIR):
    model_dir = Path(model_dir)
    key = model_dir.name
    exp_dir = model_dir / "expressions"
    mot_dir = model_dir / "motions"
    exp_dir.mkdir(exist_ok=True)
    mot_dir.mkdir(exist_ok=True)
    for name, params in EXPRESSIONS.items():
        (exp_dir / f"expr_{name}.exp3.json").write_text(
            json.dumps({"Version": 3, "Parameters": params}, ensure_ascii=False, indent=2), encoding="utf-8")
    for name, data in SMOOTH_MOTIONS.items():
        (mot_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # VTube Studio's per-model Idle Animation is looked up in "animations/".
    anim_dir = model_dir / "animations"
    anim_dir.mkdir(exist_ok=True)
    (anim_dir / "idle.motion3.json").write_text(
        json.dumps(SMOOTH_MOTIONS["idle.motion3.json"], ensure_ascii=False, indent=2), encoding="utf-8")
    m3_path = model_dir / f"{key}.model3.json"
    m3 = json.loads(m3_path.read_text(encoding="utf-8"))
    refs = m3.setdefault("FileReferences", {})
    refs["Expressions"] = [{"Name": f"expr_{n}", "File": f"expressions/expr_{n}.exp3.json"} for n in EXPRESSIONS]
    refs["Motions"] = {g: [{"File": f"motions/{fn}", "FadeInTime": fi, "FadeOutTime": fo}]
                       for g, (fn, fi, fo) in MOTION_GROUPS.items()}
    refs.pop("HitAreas", None)
    m3.setdefault("HitAreas", [])
    m3_path.write_text(json.dumps(m3, ensure_ascii=False, indent=2), encoding="utf-8")

    # Validate against the parameters the moc actually exposes.
    cdi = json.loads((model_dir / f"{key}.cdi3.json").read_text(encoding="utf-8"))
    known = {p["Id"] for p in cdi["Parameters"]}
    for label, params in EXPRESSIONS.items():
        bad = [p["Id"] for p in params if p["Id"] not in known]
        assert not bad, f"expression {label} uses unknown params {bad}"
    for fname, data in SMOOTH_MOTIONS.items():
        for curve in data["Curves"]:
            assert curve["Id"] in known, f"motion {fname} uses unknown param {curve['Id']}"
            segs = curve["Segments"]
            times = [segs[0]] + [segs[i] for i in range(3, len(segs), 3)]
            assert all(b > a for a, b in zip(times, times[1:])), f"time not increasing in {fname}/{curve['Id']}"
            assert abs(times[-1] - data["Meta"]["Duration"]) < 1e-6, f"last time != duration in {fname}"
        assert data["Meta"]["CurveCount"] == len(data["Curves"])
        assert data["Meta"]["TotalSegmentCount"] == sum(len(c["Segments"]) // 3 for c in data["Curves"])
        assert data["Meta"]["TotalPointCount"] == sum(len(c["Segments"]) // 3 + 1 for c in data["Curves"])
    return model_dir


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR
    print("installed assets in", install(target))
    print("expressions:", len(EXPRESSIONS), "motions:", len(MOTION_GROUPS))
