# -*- coding: utf-8 -*-
"""Offline arm IK solver + bake for the Yun Guo rig.

The runtime model does not evaluate IK; instead this module solves analytic
two-bone IK for a wrist target and the solved shoulder/elbow angles are baked
into ordinary ParamArm*/ParamArm*Elbow keyframes.  The wrist angle is carried
through from the authored pose.  Geometry is in canvas pixels (y down).
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

GEOM = {
    "L": {"p0": (600.0, 870.0), "p1": (760.0, 955.0), "p2": (846.0, 1044.0),
          "sign": -1.0, "sh_gain": 16.0 / 10.0, "el_gain": 14.0 / 10.0, "wr_gain": 10.0 / 10.0},
    "R": {"p0": (345.0, 890.0), "p1": (221.0, 935.0), "p2": (142.0, 1022.0),
          "sign": 1.0, "sh_gain": 16.0 / 10.0, "el_gain": 14.0 / 10.0, "wr_gain": 10.0 / 10.0},
}


def _angles(side):
    g = GEOM[side]
    p0, p1, p2 = g["p0"], g["p1"], g["p2"]
    up = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    lo = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
    l1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    l2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    return up, lo, l1, l2


def fk_wrist(side, shoulder, elbow):
    """Wrist position for joint parameters (degrees, Cubism param values)."""
    g = GEOM[side]
    up0, lo0, l1, l2 = _angles(side)
    up = up0 + g["sign"] * math.radians(shoulder * g["sh_gain"])
    lo = up + (lo0 - up0) + g["sign"] * math.radians(elbow * g["el_gain"])
    x = g["p0"][0] + l1 * math.cos(up) + l2 * math.cos(lo)
    y = g["p0"][1] + l1 * math.sin(up) + l2 * math.sin(lo)
    return (x, y)


def solve_ik(side, target, prefer_shoulder=0.0):
    """Two-bone analytic IK; returns (shoulder_param, elbow_param, error_px)."""
    g = GEOM[side]
    up0, lo0, l1, l2 = _angles(side)
    p0 = g["p0"]
    dx, dy = target[0] - p0[0], target[1] - p0[1]
    d = math.hypot(dx, dy)
    d = min(max(d, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    phi = math.atan2(dy, dx)
    ca = min(max((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1.0), 1.0)
    alpha = math.acos(ca)
    candidates = []
    for sign in (1.0, -1.0):
        up = phi + sign * alpha
        # elbow position from the shoulder
        ex, ey = p0[0] + l1 * math.cos(up), p0[1] + l1 * math.sin(up)
        # world wrist is along (dx,dy); lower-arm world angle is direction elbow->target
        tx, ty = p0[0] + dx, p0[1] + dy
        lo = math.atan2(ty - ey, tx - ex)
        q_s = (up - up0) / (g["sign"] * math.radians(g["sh_gain"]))
        rel0 = lo0 - up0
        q_e = ((lo - up) - rel0) / (g["sign"] * math.radians(g["el_gain"]))
        q_s = min(max(q_s, -10.0), 10.0)
        q_e = min(max(q_e, -10.0), 10.0)
        wx, wy = fk_wrist(side, q_s, q_e)
        err = math.hypot(wx - target[0], wy - target[1])
        candidates.append((abs(q_s - prefer_shoulder), err, q_s, q_e))
    candidates.sort(key=lambda c: (round(c[0], 2), c[1]))
    _, err, q_s, q_e = candidates[0]
    return q_s, q_e, err


def bake_side(side, poses, prefer_shoulder=0.0):
    """poses: [(t, shoulder, elbow, wrist)] authored FK poses -> IK-baked curves."""
    cs, ce, cw, rows = [], [], [], []
    for t, s, e, w in poses:
        target = fk_wrist(side, s, e)
        q_s, q_e, err = solve_ik(side, target, prefer_shoulder=s)
        cs.append((t, q_s)); ce.append((t, q_e)); cw.append((t, w))
        rows.append({"t": t, "authored": [s, e, w], "ik": [q_s, q_e, w],
                     "wrist_target": [round(target[0], 3), round(target[1], 3)],
                     "error_px": round(err, 6)})
    return {"shoulder": cs, "elbow": ce, "wrist": cw, "rows": rows,
            "max_error_px": max(r["error_px"] for r in rows)}


GREET_LEFT_POSES = [
    (0.0, 0.0, 0.0, 0.0), (0.4, 8.0, 5.0, 4.0), (0.8, 6.5, 3.0, -2.0),
    (1.2, 8.5, 6.0, 4.0), (1.6, 6.5, 3.0, -2.0), (2.0, 8.0, 5.0, 3.0),
    (2.5, 2.0, 1.0, 0.0), (3.2, 0.0, 0.0, 0.0),
    (4.0, 0.0, 0.0, 0.0),
]


def bake_greet():
    baked = bake_side("L", GREET_LEFT_POSES, prefer_shoulder=4.0)
    return baked


if __name__ == "__main__":
    baked = bake_greet()
    report = {"model": "yunguo_natural", "side": "L",
              "method": "analytic two-bone IK -> shoulder/elbow keyframes; authored wrist carried",
              "max_error_px": baked["max_error_px"], "rows": baked["rows"]}
    out = ROOT / "tools" / "v5_work" / "ik_bake_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("IK bake max wrist error px:", baked["max_error_px"], "->", out)
