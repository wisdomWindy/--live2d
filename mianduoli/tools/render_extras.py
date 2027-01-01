"""Render QC sheets for the game expressions and new one-shot motions.

Outputs:
  checks/12_expressions_sheet.png      7 expressions, face crop
  checks/11_dance_sheet.png ...        6-frame contact sheet for each new Action motion
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "vendor", "Al2d"))

from al2d import l2dcore, physics, pipeline  # noqa: E402
import make_idle_motions as mim  # noqa: E402

MODEL_DIR = mim.MODEL_DIR
CHECK_DIR = mim.CHECK_DIR
FPS = mim.FPS
NEW_MOTIONS = ["dance", "angry", "surprised", "scared", "flustered", "sorry"]


def main():
    model, textures = pipeline.load(os.path.join(MODEL_DIR, "mianduoli.model3.json"))
    phys = json.load(open(os.path.join(MODEL_DIR, "mianduoli.physics3.json"), encoding="utf-8"))
    ranges = {pid: (float(lo), float(hi)) for pid, lo, hi in zip(model.param_ids, model.param_min, model.param_max)}
    dt = 1.0 / FPS

    # --- expressions: face crop ---
    region = (520, 300, 950, 800)
    scale = 1.25
    panels = []
    for key, name, params in mim.EXPRESSIONS:
        model.reset()
        model.pose(dict(params))
        img = l2dcore.render(model, textures, scale=scale, region=region)
        panels.append(mim.rigkit_labelled(img, "%s / %s" % (name, key)))
    cols = 4
    rows = (len(panels) + cols - 1) // cols
    ph, pw = panels[0].shape[0], panels[0].shape[1]
    sheet = Image.new("RGB", (cols * pw, rows * ph), (255, 255, 255))
    for k, img in enumerate(panels):
        x, y = (k % cols) * pw, (k // cols) * ph
        sheet.paste(Image.fromarray(img), (x, y))
    sheet.save(os.path.join(CHECK_DIR, "12_expressions_sheet.png"))
    print("expressions sheet:", sheet.size)

    # --- new motions: full-body 6-frame contact sheets, physics settled as in render_preview ---
    region_full = (120, 0, 1270, 1740)
    model.reset()
    hair = {"ParamHairSide": [], "ParamHairFront": [], "ParamHairBack": []}
    for name in NEW_MOTIONS:
        data = json.load(open(os.path.join(MODEL_DIR, "motions", f"{name}.motion3.json"), encoding="utf-8"))
        dur = data["Meta"]["Duration"]
        sim = physics.Simulation(phys, ranges)
        n2 = int(round(dur * FPS))
        picks = [int(round(t * FPS)) for t in np.linspace(0, dur, 6)]
        cur = {}
        for i in range(n2 + 1):
            p = mim.eval_motion3(data, i / FPS)
            out = sim.step(p, dt)
            if i in picks:
                pp = dict(p)
                for k in hair:
                    pp[k] = out.get(k, 0.0)
                cur[i] = pp
        panels = []
        for idx in picks:
            model.pose(cur[idx])
            panels.append(mim.rigkit_labelled(
                l2dcore.render(model, textures, scale=0.32, region=region_full),
                "%s %.1fs" % (name, idx / FPS)))
        model.reset()
        row = np.concatenate(panels, axis=1)
        out_path = os.path.join(CHECK_DIR, f"11_{name}_sheet.png")
        l2dcore.save_rgb(out_path, row)
        print("motion sheet:", out_path, row.shape)


if __name__ == "__main__":
    main()
