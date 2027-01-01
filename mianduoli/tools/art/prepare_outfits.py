# -*- coding: utf-8 -*-
"""Prepare layered PSD / parts for additional Mianduoli outfits.

Each generated outfit is painted on the exact same 1373x1717 pose/canvas as the base
art.  We keep the face/hair layers untouched from the base model (commercial face
fidelity) and re-skin the clothing + headwear layers through the base layer alpha
masks, so silhouette, occlusion order and rig geometry stay identical.

Outputs:
  model/outfits/<name>/<name>_layers.psd     59-layer PSD (same ORDER as base)
  model/outfits/<name>/parts/*.png           per-layer RGBA cut-outs
  work/outfits/<name>_recomp.png             close-recomposition check vs generated art
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE_PARTS = os.path.join(ROOT, "model", "parts")
OUT_DIR = os.path.join(ROOT, "model", "outfits")
GEN_DIR = os.path.join(ROOT, "work", "outfits")
os.makedirs(OUT_DIR, exist_ok=True)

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
    "hair-near-eye",
    "eyebrow-l", "eyebrow-r",
    "hair-side-r", "hair-bang-center", "hair-horn", "hair-bang-l", "hair-side-l",
    "headband",
    "bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail",
]

# Layers whose pixels are replaced by the generated outfit painting.
OUTFIT_LAYERS = [
    "headband", "bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail",
    "petticoat", "leg-r", "leg-l", "shoe-r", "shoe-l",
    "arm-r", "arm-l",
    "dress", "dress-lace", "apron-belt", "pouch", "pouch-bow",
    "bell", "bell-pom-r", "bell-pom-l",
    "collar-r", "collar-l", "neck-ribbon",
]

OUTFITS = {
    "sakura": {"display": "樱茶和风", "src": os.path.join(GEN_DIR, "sakura2_raw.png")},
    "starry": {"display": "星夜魔法", "src": os.path.join(GEN_DIR, "starry_raw.png")},
    "winter": {"display": "雪绒冬日", "src": os.path.join(GEN_DIR, "winter2_raw.png")},
    "strawberry": {"display": "草莓甜心", "src": os.path.join(GEN_DIR, "strawberry2_raw.png")},
}


def recolor_layer(base_rgba, gen_rgb):
    """Use base layer's alpha/silhouette with the generated outfit's RGB."""
    a = base_rgba[..., 3]
    mask = a > 0
    rgb = gen_rgb.copy()
    if not mask.all():
        idx = ndi.distance_transform_edt(~mask, return_distances=False, return_indices=True)
        rgb = rgb[idx[0], idx[1]]
    out = base_rgba.copy()
    out[..., :3] = rgb
    return out


def replace_blue_residue(layers, gen_rgb):
    """The base hair layers (esp. hair-back) have old blue plaid headband edges baked in beyond
    the headband layer's alpha.  Inside a margin around the old headband/bow masks, use the new
    artwork's pixels for those hair layers so the old colour never peeks out."""
    band = layers["headband"][..., 3] > 0
    for n in ("bow-wing-r", "bow-wing-l", "bow-knot", "bow-tail"):
        band |= layers[n][..., 3] > 0
    band[:40] = False
    band[430:] = False
    grow = ndi.binary_dilation(band, iterations=46)
    changed = 0
    for n in ("hair-back", "hair-horn", "hair-side-l", "hair-side-r", "hair-bang-center", "hair-bang-l"):
        arr = layers[n]
        r, g, b = arr[..., 0].astype(int), arr[..., 1].astype(int), arr[..., 2].astype(int)
        blue = (arr[..., 3] > 0) & (b > r + 8) & (b > g + 1)
        blue[:40] = False
        blue[430:] = False
        sel = (grow | ndi.binary_dilation(blue, iterations=6)) & (arr[..., 3] > 0)
        if sel.any():
            arr[..., :3][sel] = gen_rgb[sel]
            changed += int(sel.sum())
    return changed


def write_psd(layers, psd_path, parts_dir):
    os.makedirs(parts_dir, exist_ok=True)
    W, H = layers["face"].shape[1], layers["face"].shape[0]
    for f in os.listdir(parts_dir):
        if f.endswith(".png"):
            os.remove(os.path.join(parts_dir, f))
    psd = PSDImage.new("RGBA", (W, H), color=(0, 0, 0, 0))
    for n in ORDER:
        arr = layers[n]
        im = Image.fromarray(arr, "RGBA")
        im.save(os.path.join(parts_dir, n + ".png"))
        bbox = im.getbbox()
        if not bbox:
            continue
        PixelLayer.frompil(im.crop(bbox), psd, name=n, top=bbox[1], left=bbox[0])
    psd.save(psd_path)


def recompose(layers, H, W):
    comp = np.zeros((H, W, 4), np.float32)
    comp[..., :3] = 1.0
    comp[..., 3] = 1.0
    for n in ORDER:
        arr = layers[n].astype(np.float32) / 255.0
        a = arr[..., 3:4]
        comp[..., :3] = arr[..., :3] * a + comp[..., :3] * (1.0 - a)
    return comp


def main():
    base = {n: np.array(Image.open(os.path.join(BASE_PARTS, n + ".png")).convert("RGBA")) for n in ORDER}
    H, W = base["face"].shape[:2]
    for name, meta in OUTFITS.items():
        print("== outfit", name, meta["display"], "==")
        gen = np.array(Image.open(meta["src"]).convert("RGB"))
        if gen.shape[:2] != (H, W):
            raise SystemExit("unexpected size for %s: %s" % (meta["src"], gen.shape))
        layers = {n: base[n].copy() for n in ORDER}
        for n in OUTFIT_LAYERS:
            layers[n] = recolor_layer(base[n], gen)
        n_blue = replace_blue_residue(layers, gen)
        print("  old-blue headband residue repainted px:", n_blue)
        out_dir = os.path.join(OUT_DIR, name)
        os.makedirs(out_dir, exist_ok=True)
        psd_path = os.path.join(out_dir, f"{name}_layers.psd")
        parts_dir = os.path.join(out_dir, "parts")
        write_psd(layers, psd_path, parts_dir)
        comp = recompose(layers, H, W)
        Image.fromarray(np.clip(comp[..., :3] * 255.0, 0, 255).astype(np.uint8), "RGB").save(
            os.path.join(GEN_DIR, f"{name}_recomp.png"))
        diff = np.abs(comp[..., :3] * 255.0 - gen.astype(np.float32)).max(axis=2)
        # clothing region (below neck, excluding head/face) difference
        cloth_diff = diff[760:1690, 220:1160]
        print("  psd:", psd_path)
        print("  recomp vs generated clothing: mean %.2f, p99 %.1f, >24: %d px" % (
            cloth_diff.mean(), np.percentile(cloth_diff, 99), int((cloth_diff > 24).sum())))

    summary_path = os.path.join(OUT_DIR, "outfits.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({k: {"display": v["display"], "source": os.path.relpath(v["src"], ROOT).replace("\\", "/")}
                   for k, v in OUTFITS.items()}, f, ensure_ascii=False, indent=2)
    print("wrote", summary_path)


if __name__ == "__main__":
    main()
