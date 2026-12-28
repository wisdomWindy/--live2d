# -*- coding: utf-8 -*-
"""Prepare normalized, rig-ready PSDs for the four Yunguo outfits.

The source outfit PSDs are artist layers.  This script applies the same
grouping and derived-layer pipeline as the v12 natural base:
  * one whole body sheet and one whole arm sheet per side
  * one coherent head (hair / ears / face / braids) with derived hair depth
  * real eyelid-skin sheets, iris splits, mouth parts and closed lines
  * a clean rest-pose underpaint with the arms removed
  * tail repaint where the resting arm originally hid the tail

Outfit layers (hats, capes, bags, sleeves, held props, hair decorations) are
assigned to the group they belong to; the output PSD therefore exposes the
same core layer names to the common builder.  The per-outfit assignment is in
OUTFITS below.

Run from project root:
    python tools/v5_work/prepare_outfit_layers.py
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from scipy.ndimage import binary_fill_holes

ROOT = Path(__file__).resolve().parents[2]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from prepare_layers import (full_canvas, stack, make_eyelid_skin, make_eye_line,  # noqa: E402
                            make_mouth_line, make_mouth_o, split_iris, split_mouth_parts)

OUT_DIR = ROOT / "model" / "v5"

OUTFITS = {
    "outfit01": {
        "name": "yunguo_01",
        "psd": ROOT / "model/outfits/outfit01/yunguo_01_layers.psd",
        "out_psd": OUT_DIR / "yunguo_01_natural_layers.psd",
        "tail": ["tail"],
        "body": ["hat_straw", "leg_L", "leg_R", "overalls", "cape", "toolbag"],
        "arm_r": ["arm_L"],
        "arm_l": ["arm_R"],
        "front_hair": ["hair_bun", "leaf_clip"],
        "face_extra": [],
    },
    "outfit02": {
        "name": "yunguo_02",
        "psd": ROOT / "model/outfits/outfit02/yunguo_02_layers.psd",
        "out_psd": OUT_DIR / "yunguo_02_natural_layers.psd",
        "split_haori": True,
        "tail": ["tail"],
        "body": ["leg_L", "leg_R", "dress", "haori_collar", "obi", "bell_cord", "fox_mask"],
        "arm_r": ["haori_left_sleeve", "arm_L"],
        "arm_l": ["haori_right_sleeve", "arm_R", "candy_bag"],
        "front_hair": ["hair_bun", "apple_clip"],
        "face_extra": [],
    },
    "outfit03": {
        "name": "yunguo_03",
        "psd": ROOT / "model/outfits/outfit03/yunguo_03_layers.psd",
        "out_psd": OUT_DIR / "yunguo_03_natural_layers.psd",
        # The artist's winter mouth is a closed pout only.  Keep it as the
        # closed line, but borrow the v12 open-mouth stack for speech/yawn.
        "mouth_from_base": True,
        "tail": ["tail"],
        "body": ["leg_L", "leg_R", "dress_knit", "cape", "scarf"],
        "arm_r": ["arm_L", "basket"],
        "arm_l": ["arm_R"],
        "front_hair": ["hair_bun", "pinecone_L", "pinecone_R", "earpom_L", "earpom_R"],
        "face_extra": [],
    },
    "outfit04": {
        "name": "yunguo_04",
        "psd": ROOT / "model/outfits/outfit04/yunguo_04_layers.psd",
        "out_psd": OUT_DIR / "yunguo_04_natural_layers.psd",
        "tail": ["tail", "tail_ring"],
        "body": ["leg_L", "leg_R", "dress", "robe_cape", "obi"],
        "arm_r": ["sleeve_L", "arm_L", "lantern"],
        "arm_l": ["sleeve_R", "arm_R"],
        "front_hair": ["hair_bun"],
        "face_extra": ["moon_hairpin"],
        # This outfit's mouth is painted higher/right and has fangs.  Its open
        # mouth parts are split at the detected box; the small o and closed line
        # are the standard ones translated to this mouth position.
        "mouth_shift": {"cx": 523.3, "cy": 592.4, "o_dy": -38, "close_dy": -27},
        "mouth_roi": (478, 568, 566, 616),
        "mouth_seed": (523, 592),
        "mouth_teeth_y": 589,
        "mouth_tongue_y": 590,
        "eye_layout": "outfit04",
    },
}

# Eye layout shared by outfits 1-3 (same face pose as the v12 base).
EYE_LAYOUT = {
    "l": {"iris": (589, 523, 57, 64),
          "skin_box": (490, 375, 735, 635), "skin_center": (589, 523), "skin_rx": 97, "skin_ry": 103,
          "crease": (550, 668, 520, 533),
          "box": (500, 390, 725, 620), "line": (536, 688, 541, 555)},
    "r": {"iris": (341, 525, 51, 68),
          "skin_box": (205, 380, 445, 640), "skin_center": (341, 525), "skin_rx": 95, "skin_ry": 101,
          "crease": (280, 384, 525, 538),
          "box": (215, 395, 435, 625), "line": (251, 399, 548, 561)},
}

# Outfit04 has a different head pose: both eyes sit higher and roughly 82 px
# further right, with a wider right eye.  This is the same measured layout
# (iris ellipse, eyelid-skin sheet, closed-lash arc) transformed to that pose.
OUTFIT04_EYE_LAYOUT = {
    "l": {"iris": (670.3, 484.0, 68.4, 60.2),
          "skin_box": (551, 345, 845, 589), "skin_center": (670.3, 484.0), "skin_rx": 116.4, "skin_ry": 96.8,
          "crease": (623.5, 765.5, 481.1, 493.3),
          "box": (564, 359, 834, 575), "line": (606.7, 789.1, 500.9, 514.0)},
    "r": {"iris": (419.3, 482.1, 52.0, 63.9),
          "skin_box": (281, 346, 526, 590), "skin_center": (419.3, 482.1), "skin_rx": 96.9, "skin_ry": 94.8,
          "crease": (357.1, 463.2, 482.1, 494.3),
          "box": (291, 360, 515, 576), "line": (327.5, 478.5, 503.7, 515.9)},
}


def repair_tail_under_arm(tail_img, arm_img):
    """Remove old hand remnants from the tail and repaint the hidden fur.

    The source tail layers were cut around the resting hand; some hand fringe
    stayed in the tail layer.  The hull is built from the main tail component
    plus those fringe pixels (not from stray decor bits).  xphoto shift-map
    synthesizes the fur; if unavailable, OpenCV Telea is a smooth fallback.
    """
    tail = np.array(tail_img.convert("RGBA"))
    arm = np.array(arm_img.convert("RGBA"))
    height, width = tail.shape[:2]
    alpha = (tail[..., 3] > 16).astype(np.uint8)
    arm_alpha = (arm[..., 3] > 16).astype(np.uint8)
    if not alpha.any() or not arm_alpha.any():
        return tail_img

    n, labels, stats, _ = cv2.connectedComponentsWithStats(alpha, 8)
    main_idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    main = (labels == main_idx)
    arm_zone = cv2.dilate(
        arm_alpha, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))) > 0
    rgb = tail[..., :3].astype(np.int16)
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    light = (mx > 130) & ((mx - mn) < 85)
    light_ghost = (tail[..., 3] > 8) & light & arm_zone
    near = cv2.dilate(
        (light_ghost | (arm_alpha > 0)).astype(np.uint8),
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
    dark_ghost = (tail[..., 3] > 8) & (mx < 150) & arm_zone & near
    ghost = cv2.dilate((light_ghost | dark_ghost).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    ghost &= (tail[..., 3] > 8) & arm_zone
    if not ghost.any():
        return tail_img

    pts = np.column_stack(np.nonzero(main | ghost)[::-1]).astype(np.int32)
    hull = cv2.convexHull(pts)
    hullmask = np.zeros((height, width), np.uint8)
    cv2.fillConvexPoly(hullmask, hull, 1)
    mask = (((arm_alpha > 0) | ghost) & (hullmask > 0)).astype(np.uint8)
    if not mask.any():
        return tail_img
    new_alpha = np.maximum(alpha, mask)

    ys, xs = np.nonzero(hullmask)
    x0 = max(0, int(xs.min()) - 20)
    y0 = max(0, int(ys.min()) - 20)
    x1 = min(width, int(xs.max()) + 21)
    y1 = min(height, int(ys.max()) + 21)
    crop_rgb = tail[y0:y1, x0:x1, :3].copy()
    crop_mask = mask[y0:y1, x0:x1]
    crop_old_alpha = alpha[y0:y1, x0:x1]
    mean_rgb = tail[..., :3][alpha > 0].mean(axis=0).astype(np.uint8)
    crop_rgb[crop_old_alpha == 0] = mean_rgb
    # Outfit-specific tail layers have different neighbours from the base art;
    # ShiftMap occasionally pulled colour accents (blue/white accessories) into
    # the fur.  Telea stays entirely within the surrounding fur palette and is
    # the safer choice for these four layers.
    filled = cv2.inpaint(crop_rgb, crop_mask, 7, cv2.INPAINT_TELEA)

    out = tail.copy()
    crop_out = tail[y0:y1, x0:x1, :3].copy()
    crop_out[crop_mask > 0] = filled[crop_mask > 0]
    out[y0:y1, x0:x1, :3] = crop_out
    crop_alpha = out[y0:y1, x0:x1, 3].copy()
    crop_alpha[crop_mask > 0] = 255
    out[y0:y1, x0:x1, 3] = crop_alpha
    return Image.fromarray(out, "RGBA")


def repair_body_under_arms(body_img, arm_imgs):
    """Fill the arm-shaped cutouts left in the outfit body/accessory layers.

    The source outfit body layers are cut around the resting arms, so raising
    an arm can expose a hole through the overalls, cape, hat or sleeves.  Fill
    transparent body pixels that lie under the resting arm and inside the
    body's convex hull; the newly painted pixels are hidden at rest and become
    plausible cloth / accessory texture when the arm moves away.
    """
    body = np.array(body_img.convert("RGBA"))
    alpha = (body[..., 3] > 16).astype(np.uint8)
    arm_union = np.zeros_like(alpha)
    for img in arm_imgs:
        arr = np.array(img.convert("RGBA"))
        arm_union |= (arr[..., 3] > 16).astype(np.uint8)
    if not alpha.any() or not arm_union.any():
        return body_img
    ys, xs = np.nonzero(alpha)
    hull = cv2.convexHull(np.column_stack([xs, ys]).astype(np.int32))
    hullmask = np.zeros_like(alpha)
    cv2.fillConvexPoly(hullmask, hull, 1)
    mask = (arm_union > 0) & (alpha == 0) & (hullmask > 0)
    if not mask.any():
        return body_img
    x0, y0 = max(0, int(xs.min()) - 20), max(0, int(ys.min()) - 20)
    x1, y1 = min(body.shape[1], int(xs.max()) + 21), min(body.shape[0], int(ys.max()) + 21)
    crop = body[y0:y1, x0:x1, :3].copy()
    m = mask[y0:y1, x0:x1].astype(np.uint8)
    mean_rgb = body[..., :3][alpha > 0].mean(axis=0).astype(np.uint8)
    crop[body[y0:y1, x0:x1, 3] == 0] = mean_rgb
    filled = cv2.inpaint(crop, m, 7, cv2.INPAINT_TELEA)
    out = body.copy()
    crop_out = body[y0:y1, x0:x1, :3].copy()
    crop_out[m > 0] = filled[m > 0]
    out[y0:y1, x0:x1, :3] = crop_out
    out[y0:y1, x0:x1, 3][m > 0] = 255
    return Image.fromarray(out, "RGBA")


def split_haori(haori):
    """Split the outfit02 haori layer into its two sleeves and leftover collar.

    The source haori has three connected components: a small collar/shoulder
    piece at the neck and two large hanging sleeves.  Sleeves are assigned to
    their arm groups; the collar remains body art.
    """
    arr = np.array(haori.convert("RGBA"))
    alpha = (arr[..., 3] > 8).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(alpha, 8)
    pieces = {"haori_collar": np.zeros_like(arr), "haori_left_sleeve": np.zeros_like(arr),
              "haori_right_sleeve": np.zeros_like(arr)}
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area > 20000 and x < 400:
            key = "haori_left_sleeve"
        elif area > 20000 and x > 600:
            key = "haori_right_sleeve"
        else:
            key = "haori_collar"
        sel = labels == i
        pieces[key][sel] = arr[sel]
    return {k: Image.fromarray(v, "RGBA") for k, v in pieces.items()}


def shift_canvas(image, dx, dy, size):
    arr = np.array(image.convert("RGBA"))
    out = np.zeros_like(arr)
    h, w = arr.shape[:2]
    x0, x1 = max(0, -dx), min(w, w - dx)
    y0, y1 = max(0, -dy), min(h, h - dy)
    if x1 > x0 and y1 > y0:
        out[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = arr[y0:y1, x0:x1]
    return Image.fromarray(out, "RGBA")


def split_mouth_parts_at(mouth, roi_box, seed, teeth_y, tongue_y):
    """Same segmentation as split_mouth_parts, with the mouth box supplied."""
    arr = np.asarray(mouth).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    rgb = arr[..., :3]
    bright = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    noncream = (arr[..., 3] > 80) & ~((bright > 190) & (sat < 70))
    rx0, ry0, rx1, ry1 = roi_box
    roi = (xx >= rx0) & (xx <= rx1) & (yy >= ry0) & (yy <= ry1)
    _, labels = cv2.connectedComponents((noncream & roi).astype(np.uint8), 8)
    comp = labels == labels[seed[1], seed[0]]
    opening = binary_fill_holes(comp)
    teeth = opening & (bright > 190) & (sat < 70) & (yy < teeth_y)
    tongue = (opening & ~teeth & (rgb[..., 0] > 170) & ((rgb[..., 0] - rgb[..., 1]) > 30)
              & (rgb[..., 1] > 70) & (rgb[..., 1] < 180) & (rgb[..., 2] < 170) & (yy > tongue_y))
    cavity = opening & ~teeth & ~tongue
    fill = np.median(rgb[cavity & (arr[..., 3] > 128)], axis=0)

    def make(alpha_mask):
        piece = arr.copy()
        piece[..., 3] = arr[..., 3] * alpha_mask.astype(np.float32)
        return Image.fromarray(np.clip(piece, 0, 255).astype(np.uint8), "RGBA")

    skin = arr.copy()
    skin[..., 3] = arr[..., 3] * (~opening).astype(np.float32)
    inner = arr.copy()
    inner[..., 3] = arr[..., 3] * opening.astype(np.float32)
    holes = teeth | tongue
    inner[..., :3][holes] = fill
    return {
        "mouth-skin": Image.fromarray(np.clip(skin, 0, 255).astype(np.uint8), "RGBA"),
        "mouth-inner": Image.fromarray(np.clip(inner, 0, 255).astype(np.uint8), "RGBA"),
        "mouth-teeth": make(teeth),
        "mouth-tongue": make(tongue),
    }


def prepare(config):
    psd = PSDImage.open(config["psd"])
    size = psd.size
    layers = {layer.name: full_canvas(layer, size) for layer in psd if layer.kind == "pixel"}
    extras = split_haori(layers["haori"]) if config.get("split_haori") else {}

    def src(name):
        return extras[name] if name in extras else layers[name]

    tail = stack([src(n) for n in config["tail"]])
    body_parts = [src(n) for n in config["body"]]
    arm_r = stack([src(n) for n in config["arm_r"]])
    arm_l = stack([src(n) for n in config["arm_l"]])
    front_clean = layers["hair_bun"]
    face_clean = layers["face_head"]
    front_final = stack([src(n) for n in config["front_hair"]])
    face_final = stack([src(n) for n in config.get("face_extra", [])] + [face_clean])

    # Reconstruct the tail wherever the resting screen-right arm hid it.
    tail = repair_tail_under_arm(tail, layers["arm_R"])
    # Each body layer may itself be cut around the arms.  Repair them one by
    # one (straw -> straw, cloth -> cloth, ...) before stacking, so a raised
    # arm reveals coherent layer texture instead of a mixed inpainting smear.
    body = stack([repair_body_under_arms(img, [arm_r, arm_l]) for img in body_parts])
    # Some arm-shaped gaps span several layers; fill anything still left open
    # at the composite level as a final guard against white holes.
    body = repair_body_under_arms(body, [arm_r, arm_l])

    grouped = {
        "tail": tail,
        "body": body,
        "arm-r": arm_r,
        "arm-l": arm_l,
        "front hair": front_clean,
        "ear-r": layers["ear_L"],
        "ear-l": layers["ear_R"],
        "face": face_clean,
        "braid-l": layers["braid_R"],
        "braid-r": layers["braid_L"],
        "nose": layers["nose"],
        "cheek-l": layers["cheek_R"],
        "cheek-r": layers["cheek_L"],
        "eyebrow-l": layers["brow_R"],
        "eyebrow-r": layers["brow_L"],
    }
    # Eyes use the v12 construction; outfit04 has its own measured eye pose.
    eye_layout = OUTFIT04_EYE_LAYOUT if config.get("eye_layout") == "outfit04" else EYE_LAYOUT
    base_l, iris_l = split_iris(layers["eye_R"], eye_layout["l"]["iris"])
    base_r, iris_r = split_iris(layers["eye_L"], eye_layout["r"]["iris"])
    grouped.update({"eyewhite-l": base_l, "iris-l": iris_l,
                    "eyewhite-r": base_r, "iris-r": iris_r})
    for side in ("l", "r"):
        spec = eye_layout[side]
        grouped[f"eyelid-skin-{side}"] = make_eyelid_skin(
            layers["face_head"], spec["skin_box"], spec["skin_center"],
            spec["skin_rx"], spec["skin_ry"], spec["crease"])
    for side in "lr":
        spec = eye_layout[side]
        box = spec["box"]
        line = spec["line"]
        outer_left = (side == "r")
        eye_line = make_eye_line(box, line, outer_left=outer_left)
        grouped[f"eye-lid-{side}"] = Image.new("RGBA", size, (0, 0, 0, 0))
        grouped[f"eye-lid-{side}"].paste(eye_line, (box[0], box[1]))
    mouth_box = (370, 570, 555, 685)
    if config.get("mouth_from_base"):
        base_psd = PSDImage.open(OUT_DIR / "yunguo_natural_layers.psd")
        base_layers = {layer.name: full_canvas(layer, size) for layer in base_psd if layer.kind == "pixel"}
        for name in ("mouth-o", "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue"):
            grouped[name] = base_layers[name]
        # Keep outfit03's own closed pout line (skin patch + line) as the closed
        # mouth.  It is hidden by the squash when MouthOpenY opens.
        grouped["mouth-close"] = layers["mouth"]
    elif config.get("mouth_roi"):
        base_psd = PSDImage.open(OUT_DIR / "yunguo_natural_layers.psd")
        base_layers = {layer.name: full_canvas(layer, size) for layer in base_psd if layer.kind == "pixel"}
        parts = split_mouth_parts_at(layers["mouth"], config["mouth_roi"], config["mouth_seed"],
                                     config["mouth_teeth_y"], config["mouth_tongue_y"])
        shift = config["mouth_shift"]
        dx = int(round(shift["cx"] - 466.5))
        dy = int(shift["o_dy"])
        close_dy = int(shift["close_dy"])
        # If the mouth has no recognisable teeth/tongue components, fall back to
        # the standard open-mouth painting, translated to this mouth position.
        valid = all((np.array(parts[n])[..., 3] > 8).any() for n in ("mouth-skin", "mouth-inner"))
        for name in ("mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue"):
            grouped[name] = parts[name] if valid else shift_canvas(base_layers[name], dx, dy, size)
        grouped["mouth-o"] = shift_canvas(base_layers["mouth-o"], dx, dy, size)
        grouped["mouth-close"] = shift_canvas(base_layers["mouth-close"], dx, close_dy, size)
    else:
        grouped["mouth-o"] = make_mouth_o(layers["face_head"], mouth_box)
        grouped["mouth-close"] = Image.new("RGBA", size, (0, 0, 0, 0))
        grouped["mouth-close"].paste(make_mouth_line(mouth_box), (mouth_box[0], mouth_box[1]))
        grouped.update(split_mouth_parts(layers["mouth"]))

    base_order = ["tail", "body", "arm-r", "arm-l",
                  "front hair", "ear-r", "ear-l", "face",
                  "braid-l", "braid-r",
                  "eyelid-skin-l", "eyelid-skin-r",
                  "eyewhite-l", "iris-l", "eyewhite-r", "iris-r",
                  "nose", "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue",
                  "cheek-l", "cheek-r", "eye-lid-l", "eye-lid-r", "mouth-close", "mouth-o",
                  "eyebrow-l", "eyebrow-r"]

    # Clean rest pose for the underpaint / hair-depth copies.  Arms and the
    # outfit head decorations are intentionally absent here.
    rest_rgba = stack([grouped[n] for n in base_order
                       if n not in ("eye-lid-l", "eye-lid-r", "arm-r", "arm-l")])
    rest_arr = np.asarray(rest_rgba).copy()
    hair_arr = rest_arr.copy()
    region = np.zeros(hair_arr.shape[:2], float)
    region[15:395, 150:940] = 1.0
    hair_arr[..., 3] = (hair_arr[..., 3].astype(np.float32) * region).astype(np.uint8)
    grouped["hair-back"] = Image.fromarray(hair_arr.copy(), "RGBA")
    left_half = hair_arr.copy(); left_half[:, 520:, :] = 0
    right_half = hair_arr.copy(); right_half[:, :520, :] = 0
    grouped["hair-side-r"] = Image.fromarray(left_half, "RGBA")
    grouped["hair-side-l"] = Image.fromarray(right_half, "RGBA")
    solid = (rest_arr[..., 3] > 240).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    inset = cv2.erode(solid, kernel, iterations=1)
    region_mask = np.zeros_like(inset)
    for x0, y0, x1, y1 in ((620, 560, 1040, 1360), (200, 580, 620, 900), (150, 15, 940, 600),
                            (20, 750, 470, 1180), (540, 730, 1000, 1180)):
        region_mask[y0:y1, x0:x1] = 1
    inset &= region_mask
    rest_arr[..., 3] = (rest_arr[..., 3].astype(np.float32)
                        * cv2.GaussianBlur(inset.astype(np.float32), (5, 5), 1.2)).astype(np.uint8)
    grouped["backdrop"] = Image.fromarray(rest_arr, "RGBA")

    # Now add the outfit's head decorations to the final visible front layers.
    grouped["front hair"] = front_final
    grouped["face"] = face_final
    insert_at = base_order.index("front hair")
    base_order[insert_at:insert_at] = ["hair-back", "hair-side-r", "hair-side-l"]
    order = ["backdrop"] + base_order

    out = PSDImage.new("RGBA", size, (0, 0, 0, 0))
    for name in order:
        image = grouped[name]
        alpha = np.asarray(image)[..., 3]
        ys, xs = np.nonzero(alpha)
        assert len(xs), f"empty layer {name} in {config['name']}"
        box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        PixelLayer.frompil(image.crop(box), out, name=name, top=box[1], left=box[0])
    config["out_psd"].parent.mkdir(parents=True, exist_ok=True)
    out.save(config["out_psd"])
    print("saved", config["out_psd"], "layers:", len(order), "size:", size)


def main():
    for config in OUTFITS.values():
        prepare(config)


if __name__ == "__main__":
    main()
