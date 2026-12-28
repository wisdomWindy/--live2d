# -*- coding: utf-8 -*-
"""Rebuild Yunguo's base model and four outfits with the v12 natural rig standard.

The PSDs prepared by ``prepare_outfit_layers.py`` expose the same 33 core
layers as the v12 natural model.  This script uses the v12 builder for all
rigging (weighted arm warps, head feature parallax, Parts, physics, 30 Hz
motion assets), then adds the seven outfit-specific controls that the old
27-parameter models already exposed (brow X / angle / form and cheek).

The base entry reuses the normalized 34-layer v12 natural PSD (including the
gourd) so the legacy 27-parameter pack ships the same structure as the four
outfits.  Run from project root:
    python tools/v5_work/build_outfit_natural.py [base outfit01 ...]
With no arguments all five models are built.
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
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_yunguo_natural as base  # noqa: E402
from al2d import rigkit  # noqa: E402

PARAMS = list(base.PARAMS) + [
    ("ParamBrowLX", "Brow L X", -1.0, 1.0, 0.0, "NONE"),
    ("ParamBrowRX", "Brow R X", -1.0, 1.0, 0.0, "NONE"),
    ("ParamBrowLAngle", "Brow L Angle", -1.0, 1.0, 0.0, "NONE"),
    ("ParamBrowRAngle", "Brow R Angle", -1.0, 1.0, 0.0, "NONE"),
    ("ParamBrowLForm", "Brow L Form", -1.0, 1.0, 0.0, "NONE"),
    ("ParamBrowRForm", "Brow R Form", -1.0, 1.0, 0.0, "NONE"),
    ("ParamCheek", "Cheek", 0.0, 1.0, 0.0, "NONE"),
]
EXTRA_PARAMS = [p[0] for p in PARAMS[-7:]]


def make_arm_geom(r_sh, r_el, r_wr, r_p0, r_p1, l_sh, l_el, l_wr, l_p0, l_p1,
                  shoulder_max=55.0, elbow_max=32.0, wrist_max=28.0,
                  l_shoulder_max=None, l_elbow_max=None, l_wrist_max=None):
    sm, em, wm = float(shoulder_max), float(elbow_max), float(wrist_max)
    lsm = sm if l_shoulder_max is None else float(l_shoulder_max)
    lem = em if l_elbow_max is None else float(l_elbow_max)
    lwm = wm if l_wrist_max is None else float(l_wrist_max)
    def one(mesh, p0, p1, sh, el, wr, s_angles, e_angles, w_angles):
        return {
            "mesh": mesh, "p0": p0, "p1": p1,
            "shoulder": {"name": f"arm_{'r' if mesh == 'arm-r' else 'l'}_shoulder",
                         "deformer": f"WarpArm{'R' if mesh == 'arm-r' else 'L'}Shoulder",
                         "param": f"ParamArm{'R' if mesh == 'arm-r' else 'L'}",
                         "pivot": sh, "start_s": 0.02, "ramp": 0.32, "angles": s_angles},
            "elbow": {"name": f"arm_{'r' if mesh == 'arm-r' else 'l'}_elbow",
                      "deformer": f"WarpArm{'R' if mesh == 'arm-r' else 'L'}Elbow",
                      "param": f"ParamArm{'R' if mesh == 'arm-r' else 'L'}Elbow",
                      "pivot": el, "start_s": 0.42, "ramp": 0.32, "angles": e_angles},
            "wrist": {"name": f"arm_{'r' if mesh == 'arm-r' else 'l'}_hand",
                      "deformer": f"WarpArm{'R' if mesh == 'arm-r' else 'L'}Wrist",
                      "param": f"ParamArm{'R' if mesh == 'arm-r' else 'L'}Wrist",
                      "pivot": wr, "start_s": 0.73, "ramp": 0.24, "angles": w_angles},
        }
    return {
        "r": one("arm-r", r_p0, r_p1, r_sh, r_el, r_wr,
                 (-sm, 0.0, sm), (-em, 0.0, em), (-wm, 0.0, wm)),
        "l": one("arm-l", l_p0, l_p1, l_sh, l_el, l_wr,
                 (lsm, 0.0, -lsm), (lem, 0.0, -lem), (lwm, 0.0, -lwm)),
    }


OUTFITS = {
    # The legacy five-pack base model.  It has the same face/body art as the
    # v12 natural model, so its already-normalized PSD is reused directly.
    # The seven extra controls keep its 13 original expressions working.
    "base": {
        "name": "yunguo", "key": "base",
        "psd": ROOT / "model/v5/yunguo_natural_layers.psd",
        "cmo3": ROOT / "model/yunguo.cmo3",
        "runtime": ROOT / "model/vts/yunguo",
        "arm_geom": None,
        "head": None, "mouth": None, "eye_pivots": None,
    },
    "outfit01": {
        "name": "yunguo_01", "key": "outfit01",
        "psd": ROOT / "model/v5/yunguo_01_natural_layers.psd",
        "cmo3": ROOT / "model/outfits/outfit01/yunguo_01.cmo3",
        "runtime": ROOT / "model/vts/yunguo_01",
        "arm_geom": make_arm_geom((345, 915), (225, 965), (140, 1055), (345, 830), (55, 1120),
                                  (600, 900), (760, 980), (850, 1070), (600, 815), (970, 1140),
                                  shoulder_max=32.0, elbow_max=22.0, wrist_max=24.0,
                                  l_shoulder_max=16.0, l_elbow_max=12.0, l_wrist_max=20.0),
        "head": None, "mouth": None, "eye_pivots": None,
    },
    "outfit02": {
        "name": "yunguo_02", "key": "outfit02",
        "psd": ROOT / "model/v5/yunguo_02_natural_layers.psd",
        "cmo3": ROOT / "model/outfits/outfit02/yunguo_02.cmo3",
        "runtime": ROOT / "model/vts/yunguo_02",
        "arm_geom": make_arm_geom((335, 890), (210, 1000), (95, 1070), (335, 810), (35, 1130),
                                  (735, 830), (845, 865), (930, 880), (735, 750), (1010, 945),
                                  shoulder_max=15.0, elbow_max=12.0, wrist_max=16.0),
        "head": None, "mouth": None, "eye_pivots": None,
    },
    "outfit03": {
        "name": "yunguo_03", "key": "outfit03",
        "psd": ROOT / "model/v5/yunguo_03_natural_layers.psd",
        "cmo3": ROOT / "model/outfits/outfit03/yunguo_03.cmo3",
        "runtime": ROOT / "model/vts/yunguo_03",
        "arm_geom": make_arm_geom((345, 960), (220, 1020), (105, 1085), (345, 880), (35, 1135),
                                  (620, 955), (760, 1035), (860, 1095), (600, 875), (965, 1160),
                                  shoulder_max=28.0, elbow_max=20.0, wrist_max=22.0),
        "head": None, "mouth": None, "eye_pivots": None,
    },
    "outfit04": {
        "name": "yunguo_04", "key": "outfit04",
        "psd": ROOT / "model/v5/yunguo_04_natural_layers.psd",
        "cmo3": ROOT / "model/outfits/outfit04/yunguo_04.cmo3",
        "runtime": ROOT / "model/vts/yunguo_04",
        "arm_geom": make_arm_geom((345, 870), (250, 855), (160, 820), (345, 780), (35, 850),
                                  (620, 870), (770, 980), (890, 1070), (600, 790), (1000, 1150),
                                  shoulder_max=18.0, elbow_max=14.0, wrist_max=20.0),
        "head": {"center_x": 551.0, "hair_center_x": 551.0},
        "mouth": {"cx": 523.3, "open_y": 592.4, "o_y": 592.4, "close_y": 592.4},
        "eye_pivots": {"l": 517.0, "r": 519.0},
    },
}


def _brow_axes(mesh, px, pang, pform):
    left, top, right, bottom = base.drawn_box(mesh)
    cx, cy = (left + right) / 2.0, (top + bottom) / 2.0

    def shift_x(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        out[:, 0] += float(key) * 6.0
        return out

    def rotate(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        a = math.radians(float(key) * 9.0)
        dx, dy = out[:, 0] - cx, out[:, 1] - cy
        out[:, 0] = cx + dx * math.cos(a) - dy * math.sin(a)
        out[:, 1] = cy + dx * math.sin(a) + dy * math.cos(a)
        return out

    def form(shape, key, values):
        out = np.asarray(shape, np.float64).copy()
        out[:, 1] = cy + (out[:, 1] - cy) * (1.0 + 0.12 * float(key))
        return out

    rigkit.add_axis(mesh, px, [-1.0, 0.0, 1.0], shift_x)
    rigkit.add_axis(mesh, pang, [-1.0, 0.0, 1.0], rotate)
    rigkit.add_axis(mesh, pform, [-1.0, 0.0, 1.0], form)


def bind_extra_parameters(meshes, P):
    for side, tag in (("l", "L"), ("r", "R")):
        _brow_axes(meshes[f"eyebrow-{side}"], P[f"ParamBrow{tag}X"],
                   P[f"ParamBrow{tag}Angle"], P[f"ParamBrow{tag}Form"])
    for side in ("l", "r"):
        mesh = meshes[f"cheek-{side}"]
        left, top, right, bottom = base.drawn_box(mesh)
        cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
        rest = mesh.vertices.astype(np.float64).copy()
        mesh.bind(P["ParamCheek"], [0.0, 1.0])
        for index, factor in enumerate((1.0, 1.15)):
            shape = rest.copy()
            shape[:, 0] = cx + (shape[:, 0] - cx) * factor
            shape[:, 1] = cy + (shape[:, 1] - cy) * factor
            mesh.set_form(index, shape)


def one_outfit(key, config):
    name = config["name"]
    runtime_dir = config["runtime"]
    old_model3_path = runtime_dir / f"{name}.model3.json"
    old_model3 = json.loads(old_model3_path.read_text(encoding="utf-8"))

    build_dir = ROOT / "tools" / "v5_work" / "build_outfits" / key
    if build_dir.exists():
        shutil.rmtree(build_dir)
    build_dir.mkdir(parents=True, exist_ok=True)
    check_dir = ROOT / "docs" / "diagnostics" / "outfits" / key
    check_dir.mkdir(parents=True, exist_ok=True)

    def rig(project, meshes, P, size):
        result = base.rig(project, meshes, P, size, arm_geom=config["arm_geom"],
                          mouth=config["mouth"], eye_pivots=config["eye_pivots"],
                          head_config=config["head"])
        bind_extra_parameters(meshes, P)
        return result

    built = rigkit.build(
        name, str(config["psd"]), str(build_dir), rig=rig,
        mesh_spacing={
            "eyewhite-l": 16, "eyewhite-r": 16, "mouth-skin": 12, "mouth-inner": 10,
            "mouth-teeth": 8, "mouth-tongue": 8, "mouth-o": 10,
            "iris-l": 12, "iris-r": 12,
            "face": 26, "front hair": 26, "body": 30, "tail": 28,
            "braid-l": 14, "braid-r": 14, "backdrop": 30,
            "hair-back": 26, "hair-side-l": 26, "hair-side-r": 26,
            "arm-l": 12, "arm-r": 12,
        },
        clipped_by={}, parameters=PARAMS)
    rigkit.convert(built, physics_data=base.physics_data())

    # Verify the Core model and the derived parts.
    built.regions = rigkit.measure_regions(built.meshes, built.size)
    figure = built.regions["figure"]
    head = rigkit.padded((120, 10, 960, 860), 20, 20, built.size)
    rigkit.report_rest(built, {"ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0, "ParamMouthOpenY": 0.0},
                       skip_in_psd=("eye-lid-l", "eye-lid-r", "mouth-skin", "mouth-inner",
                                    "mouth-teeth", "mouth-tongue", "mouth-o"))
    rigkit.report_positions(built)

    model, textures = built.model, built.textures
    base.save_sheet(check_dir / "04_head_turn_5x5.png", model, textures,
                    [(f"X {x:+d}  Y {y:+d}", {"ParamAngleX": x, "ParamAngleY": y})
                     for y in (30, 15, 0, -15, -30) for x in (-30, -15, 0, 15, 30)],
                    head, 0.45, 5)
    base.save_sheet(check_dir / "09_arms_sheet.png", model, textures, [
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
                                 "ParamAngleZ": 8.0, "ParamEyeLSmile": 0.8, "ParamEyeRSmile": 0.8}),
    ], figure, 0.4, 4)

    # Copy editable source and merge the runtime into the existing outfit pack.
    config["cmo3"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(built.cmo3_path, config["cmo3"])
    built_runtime = build_dir / "runtime"
    new_model3 = json.loads((built_runtime / f"{name}.model3.json").read_text(encoding="utf-8"))
    for size in ("2048", "4096"):
        old_page = runtime_dir / f"{name}.{size}"
        if old_page.exists():
            shutil.rmtree(old_page)
    for entry in built_runtime.iterdir():
        if entry.name == f"{name}.model3.json":
            continue
        target = runtime_dir / entry.name
        if entry.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(entry, target)
        else:
            shutil.copyfile(entry, target)
    physics_src = build_dir / "hair.physics3.json"
    shutil.copyfile(physics_src, runtime_dir / f"{name}.physics3.json")

    # Keep the outfit's own expression/motion list and editor metadata.
    fr = old_model3["FileReferences"]
    fr["Moc"] = new_model3["FileReferences"]["Moc"]
    fr["Textures"] = new_model3["FileReferences"]["Textures"]
    fr["DisplayInfo"] = new_model3["FileReferences"]["DisplayInfo"]
    fr["Physics"] = f"{name}.physics3.json"
    old_model3_path.write_text(json.dumps(old_model3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "name": name, "outfit": key,
        "consistent": bool(model.consistent),
        "parameters": int(model.param_count),
        "parts": int(model.part_count),
        "drawables": int(model.drawable_count),
        "core_vertices": int(sum(len(v) for v in model.vertices_px())),
        "moc_bytes": os.path.getsize(built.model3_path.replace(".model3.json", ".moc3")),
        "bound_params": [p.id for p in rigkit.bound_parameters(built.project)],
        "extra_params": EXTRA_PARAMS,
        "motion_sample_hz": 30,
    }
    (check_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("BUILT", key, json.dumps(summary, ensure_ascii=False))


def main():
    keys = sys.argv[1:] or list(OUTFITS)
    for key in keys:
        if key not in OUTFITS:
            raise SystemExit(f"unknown outfit: {key}")
        one_outfit(key, OUTFITS[key])


if __name__ == "__main__":
    main()
