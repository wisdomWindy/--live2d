# -*- coding: utf-8 -*-
"""Build the clean rig PSD for the natural VTube Studio model.

The old model rotated every small part separately and tore apart.  This script
regroups the same official-style v2 artwork into the layers a robust rig needs:
one coherent head, one coherent body, a separate tail, whole eyes, and painted
closed-eye / closed-mouth covers used by the blink and lip-sync recipes.

Run from the project root:
    python tools/v5_work/prepare_layers.py
"""
import json
import math
import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from scipy.ndimage import binary_fill_holes as cv2_ndi_binary_fill_holes

ROOT = Path(__file__).resolve().parents[2]
SRC_PSD = ROOT / "model" / "yunguo_layers.psd"
OUT_DIR = ROOT / "model" / "v5"
OUT_PSD = OUT_DIR / "yunguo_natural_layers.psd"
CROPS = ROOT / "tools" / "v5_work" / "crops"


def full_canvas(layer, size):
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(layer.topil().convert("RGBA"), (layer.left, layer.top))
    return canvas


def stack(images):
    """Alpha-composite full-canvas RGBA images, bottom to top."""
    base = Image.new("RGBA", images[0].size, (0, 0, 0, 0))
    for image in images:
        base.alpha_composite(image)
    return base


def bezier_points(p0, p1, p2, steps=160):
    out = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        out.append((x, y, t))
    return out


def stroke_tapered(draw, points, radius_at, fill, scale=4):
    """Draw a smooth tapered stroke on a supersampled canvas."""
    for x, y, t in points:
        r = radius_at(t) * scale
        cx, cy = x * scale, y * scale
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def make_eye_line(box, closed_line, outer_left, scale=4):
    """Transparent closed-eyelid lash line (coordinates in canvas px)."""
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) * scale, (y1 - y0) * scale
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(line_layer)
    lx0, lx1, peak_y, end_y = closed_line
    lx0 -= x0
    lx1 -= x0
    peak_y -= y0
    end_y -= y0
    # gentle upward arch: ends lower, middle higher (cute closed-eye curve)
    p0 = (lx0, end_y)
    p2 = (lx1, end_y)
    p1 = ((lx0 + lx1) / 2.0, 2 * peak_y - end_y)
    pts = bezier_points(p0, p1, p2)
    radius = lambda t: 2.0 + 4.6 * (math.sin(math.pi * t) ** 0.65)
    stroke_tapered(d, pts, radius, (56, 33, 25, 255), scale)
    # soft outer lash flick on the outer side of each eye
    outer_x = lx0 if outer_left else lx1
    direction = -1 if outer_left else 1
    flick = [(outer_x, end_y + 1.5, 0.0), (outer_x + direction * 4, end_y + 5.0, 0.5),
             (outer_x + direction * 9, end_y + 4.0, 1.0)]
    # draw small interpolated circles along the flick
    for i in range(12):
        t = i / 11.0
        fx = outer_x + direction * (9 * t)
        fy = end_y + 1.5 + 4.5 * math.sin(math.pi * t) * 0.9
        rr = (2.4 * (1 - t) + 0.6) * scale
        d.ellipse((fx * scale - rr, fy * scale - rr, fx * scale + rr, fy * scale + rr),
                  fill=(56, 33, 25, 255))
    return line_layer.resize(((x1 - x0), (y1 - y0)), Image.LANCZOS)


def make_mouth_line(box, scale=4):
    """Transparent closed-mouth smile line."""
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) * scale, (y1 - y0) * scale
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(line_layer)
    # soft closed smile under the fox muzzle: coordinates are canvas px
    p0, p1, p2 = (405 - x0, 619 - y0), (468 - x0, 653 - y0), (528 - x0, 619 - y0)
    pts = bezier_points(p0, p1, p2)
    radius = lambda t: 1.3 + 1.6 * (math.sin(math.pi * t) ** 0.7)
    stroke_tapered(d, pts, radius, (88, 46, 34, 255), scale)
    # tiny warm lower-lip highlight just under the smile line
    pts2 = bezier_points((432 - x0, 636 - y0), (466 - x0, 648 - y0), (501 - x0, 634 - y0))
    stroke_tapered(d, pts2, lambda t: 0.5 + 0.9 * math.sin(math.pi * t), (216, 140, 112, 125), scale)
    return line_layer.resize(((x1 - x0), (y1 - y0)), Image.LANCZOS)


def split_iris(eye, ellipse):
    """Split one painted eye into (base with clean sclera, movable iris+highlights).

    ellipse = (canvas cx, cy, rx, ry) around the iris.  The iris layer keeps
    the original painted iris (with its highlights); the base gets a clean
    cream eye-white under it, so the iris can follow the gaze without leaving
    a ghost of itself behind.
    """
    arr = np.asarray(eye).astype(np.float32)
    h, w = arr.shape[:2]
    cx, cy, rx, ry = ellipse
    # coordinates are layer-local for the full-canvas image we pass in
    yy, xx = np.mgrid[0:h, 0:w]
    u = (xx - cx) / rx
    v = (yy - cy) / ry
    d = np.sqrt(u * u + v * v)
    mask = (d <= 1.0)

    # sample the eye-white ring just outside the iris: bright, low-saturation
    ring = (d > 1.06) & (d < 1.32) & (arr[..., 3] > 220)
    rgb = arr[..., :3]
    bright = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    ring &= (bright > 165) & (sat < 95)
    if ring.sum() < 30:
        ring = (d > 1.05) & (d < 1.5) & (arr[..., 3] > 200) & (bright > 130)
    cream = np.median(rgb[ring], axis=0)
    # gentle vertical shading: slightly lighter centre, warmer edge
    t = np.clip(d, 0.0, 1.0)[..., None]
    fill = cream[None, None, :] * (1.035 - 0.075 * t)
    fill[..., 1] -= 0.012 * 255 * (1 - t[..., 0])   # keep cream warm
    fill = np.clip(fill, 0, 255)

    iris = arr.copy()
    iris[..., 3] = arr[..., 3] * mask
    base = arr.copy()
    base[..., :3] = np.where(mask[..., None], fill, rgb)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGBA"), Image.fromarray(
        np.clip(iris, 0, 255).astype(np.uint8), "RGBA")


def split_arm(arm, p0, p1, cut1, cut2):
    """Partition one arm image along two perpendicular cuts into upper / lower / hand.

    s is the fraction along the shoulder->hand axis.  Every pixel belongs to
    exactly one layer, so the pieces composite back to the original at rest.
    """
    arr = np.asarray(arm).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    s = ((xx - p0[0]) * dx + (yy - p0[1]) * dy) / float(dx * dx + dy * dy)
    masks = [s < cut1, (s >= cut1) & (s < cut2), s >= cut2]
    out = []
    for mask in masks:
        piece = arr.copy()
        piece[..., 3] *= mask.astype(np.float32)
        out.append(Image.fromarray(np.clip(piece, 0, 255).astype(np.uint8), "RGBA"))
    return out


def make_mouth_o(face_head, box, center=(466, 630), rx=15, ry=18, scale=4):
    """Small rounded 'o' mouth (for soft speaking) on a feathered cream patch."""
    x0, y0, x1, y1 = box
    base = face_head.crop(box).convert("RGBA")
    w, h = base.size
    arr = np.asarray(base).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = center[0] - x0, center[1] - y0
    d = np.sqrt(((xx - cx) / 88.0) ** 2 + ((yy - cy) / 50.0) ** 2)
    radial = np.clip((1.06 - d) / 0.18, 0.0, 1.0)
    radial = radial * radial * (3 - 2 * radial)
    arr[..., 3] *= radial
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx_s, cy_s = cx * scale, cy * scale
    rx_s, ry_s = rx * scale, ry * scale
    # maroon interior with a warm dark outline
    draw.ellipse((cx_s - rx_s, cy_s - ry_s, cx_s + rx_s, cy_s + ry_s), fill=(112, 45, 34, 255))
    draw.ellipse((cx_s - rx_s, cy_s - ry_s, cx_s + rx_s, cy_s + ry_s), outline=(74, 31, 24, 255), width=3 * scale)
    # tongue in the lower half
    tx, ty = rx_s * 0.62, ry_s * 0.66
    draw.ellipse((cx_s - tx, cy_s + 0.10 * ry_s, cx_s + tx, cy_s + 0.10 * ry_s + 2 * ty), fill=(229, 136, 118, 255))
    # small warm upper shadow
    draw.arc((cx_s - rx_s * 0.86, cy_s - ry_s * 0.86, cx_s + rx_s * 0.86, cy_s + ry_s * 0.86),
             start=205, end=335, fill=(78, 32, 25, 160), width=2 * scale)
    small = layer.resize((w, h), Image.LANCZOS)
    base.alpha_composite(small)
    full = Image.new("RGBA", face_head.size, (0, 0, 0, 0))
    full.paste(base, (x0, y0))
    return full


def make_eyelid_skin(face_head, box, center, rx, ry, crease, scale=4):
    """Independent eyelid skin layer (hidden under the open eye, exposed by blink/smile).

    Takes the face pixels around the eye, softly smooths away the inpaint marks
    and paints a subtle upper-eyelid crease.  It sits under the open eye art,
    so at rest it is invisible; when the eye base squashes shut, this clean
    skin sheet becomes the visible eyelid.
    """
    x0, y0, x1, y1 = box
    base = face_head.crop(box).convert("RGBA")
    arr = np.asarray(base).astype(np.float32)
    h, w = arr.shape[:2]
    blurred = cv2.GaussianBlur(arr[..., :3], (0, 0), 7.5)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = center[0] - x0, center[1] - y0
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    mix = np.clip((1.02 - d) / 0.28, 0.0, 1.0)
    mix = mix * mix * (3 - 2 * mix)
    rgb = arr[..., :3] * (1 - mix[..., None]) + blurred * mix[..., None]
    feather = np.clip((1.04 - d) / 0.14, 0.0, 1.0)
    feather = feather * feather * (3 - 2 * feather)
    arr[..., :3] = rgb
    arr[..., 3] = arr[..., 3] * feather
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    line_layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(line_layer)
    ax0, ax1, peak_y, end_y = crease
    p0 = ((ax0 - x0), (end_y - y0))
    p2 = ((ax1 - x0), (end_y - y0))
    p1 = (((ax0 + ax1) / 2.0 - x0), (2 * peak_y - end_y - y0))
    pts = bezier_points(p0, p1, p2)
    for x, y, t in pts:
        r = (0.45 + 0.9 * math.sin(math.pi * t) ** 0.7) * scale
        cxx, cyy = x * scale, y * scale
        draw.ellipse((cxx - r, cyy - r, cxx + r, cyy + r), fill=(126, 68, 48, 135))
    out.alpha_composite(line_layer.resize((w, h), Image.LANCZOS))
    full = Image.new("RGBA", face_head.size, (0, 0, 0, 0))
    full.paste(out, (x0, y0))
    return full


def split_mouth_parts(mouth):
    """Split the open-mouth painting into skin / cavity / teeth / tongue layers.

    A connected non-cream region starting inside the mouth gives the opening;
    filling its holes includes the teeth.  Bright low-saturation pixels in the
    upper opening are teeth, warm pink pixels in the lower opening are tongue,
    and the rest is the dark cavity + lip outline.  The interior under the
    teeth/tongue is filled with the median cavity colour so the layers still
    composite exactly to the source at rest.
    """
    arr = np.asarray(mouth).astype(np.float32)
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    rgb = arr[..., :3]
    bright = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    noncream = (arr[..., 3] > 80) & ~((bright > 190) & (sat < 70))
    roi = (xx >= 385) & (xx <= 545) & (yy >= 585) & (yy <= 675)
    _, labels = cv2.connectedComponents((noncream & roi).astype(np.uint8), 8)
    comp = labels == labels[640, 466]
    opening = cv2_ndi_binary_fill_holes(comp)
    teeth = opening & (bright > 190) & (sat < 70) & (yy < 632)
    tongue = (opening & ~teeth & (rgb[..., 0] > 170) & ((rgb[..., 0] - rgb[..., 1]) > 30)
              & (rgb[..., 1] > 70) & (rgb[..., 1] < 180) & (rgb[..., 2] < 170) & (yy > 632))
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


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CROPS.mkdir(parents=True, exist_ok=True)
    psd = PSDImage.open(SRC_PSD)
    size = psd.size
    layers = {layer.name: full_canvas(layer, size) for layer in psd if layer.kind == "pixel"}
    missing = {"tail", "leg_L", "leg_R", "overalls", "arm_L", "arm_R", "gourd", "hair_bun",
               "ear_L", "ear_R", "face_head", "braid_L", "braid_R", "brow_L", "brow_R",
               "eye_L", "eye_R", "nose", "mouth", "cheek_L", "cheek_R"} - set(layers)
    assert not missing, f"missing layers: {sorted(missing)}"

    # Grouped artwork (character's left is screen right, hence -l swaps).
    grouped = {
        "tail": layers["tail"],
        "body": stack([layers[n] for n in ("leg_L", "leg_R", "overalls")]),
        "gourd": layers["gourd"],
        "front hair": layers["hair_bun"],
        "ear-r": layers["ear_L"],      # character's right = screen left
        "ear-l": layers["ear_R"],      # character's left = screen right
        "face": layers["face_head"],
        "braid-l": layers["braid_R"],
        "braid-r": layers["braid_L"],
        "nose": layers["nose"],
        "mouth": layers["mouth"],
        "cheek-l": layers["cheek_R"],
        "cheek-r": layers["cheek_L"],
    }
    # Eyes: split painted iris + highlights from the eye-white/lash base.
    # (screen right eye = character's left, hence -l)
    base_l, iris_l = split_iris(layers["eye_R"], (589, 523, 57, 64))
    base_r, iris_r = split_iris(layers["eye_L"], (341, 525, 51, 68))
    grouped.update({
        "eyewhite-l": base_l, "iris-l": iris_l,
        "eyewhite-r": base_r, "iris-r": iris_r,
    })
    # Independent eyelid skin sheets under the eyes.
    grouped["eyelid-skin-l"] = make_eyelid_skin(
        layers["face_head"], (490, 375, 735, 635), (589, 523), 97, 103, (550, 668, 520, 533))
    grouped["eyelid-skin-r"] = make_eyelid_skin(
        layers["face_head"], (205, 380, 445, 640), (341, 525), 95, 101, (280, 384, 525, 538))
    # Arms: upper sleeve / forearm / paw, split for shoulder-elbow-wrist joints.
    # screen-left arm = character's right (arm-r); screen-right = character's left (arm-l)
    for side, src_name, p0, p1, c1, c2 in (
            ("r", "arm_L", (345, 800), (70, 1100), 0.45, 0.74),
            ("l", "arm_R", (600, 790), (920, 1120), 0.50, 0.77)):
        upper, lower, hand = split_arm(layers[src_name], p0, p1, c1, c2)
        grouped[f"arm-{side}-upper"] = upper
        grouped[f"arm-{side}-lower"] = lower
        grouped[f"arm-{side}-hand"] = hand
    grouped["iris-l"].crop((510, 440, 670, 600)).convert("RGB").resize((480, 480), Image.LANCZOS).save(
        CROPS / "iris_l_preview.png")
    grouped["iris-r"].crop((270, 440, 420, 600)).convert("RGB").resize((450, 480), Image.LANCZOS).save(
        CROPS / "iris_r_preview.png")
    grouped["eyewhite-l"].crop((500, 390, 725, 620)).convert("RGB").resize((450, 460), Image.LANCZOS).save(
        CROPS / "eyewhite_l_base_preview.png")
    grouped["eyewhite-r"].crop((215, 395, 435, 625)).convert("RGB").resize((440, 460), Image.LANCZOS).save(
        CROPS / "eyewhite_r_base_preview.png")

    # Closed-eye lash lines and closed-mouth smile line.  The open eye/mouth
    # layers themselves are squashed vertically by the rig; these transparent
    # line layers take over only while the feature is closed.
    eye_boxes = {
        "l": (500, 390, 725, 620),    # screen right eye (character's left)
        "r": (215, 395, 435, 625),    # screen left eye (character's right)
    }
    eye_line = {
        "l": (536, 688, 541, 555),    # x0, x1, peak y, end y
        "r": (251, 399, 548, 561),
    }
    for side in "lr":
        box = eye_boxes[side]
        line = make_eye_line(box, eye_line[side], outer_left=(side == "r"))
        grouped[f"eye-lid-{side}"] = Image.new("RGBA", size, (0, 0, 0, 0))
        grouped[f"eye-lid-{side}"].paste(line, (box[0], box[1]))
        # preview: closed state = face under the eye + the lash line
        preview = grouped["face"].copy()
        preview.alpha_composite(grouped[f"eye-lid-{side}"], (0, 0))
        preview.crop(box).convert("RGB").save(CROPS / f"cover_eye_{side}.png")

    mouth_box = (370, 570, 555, 685)
    mouth_line = make_mouth_line(mouth_box)
    grouped["mouth-o"] = make_mouth_o(layers["face_head"], mouth_box)
    grouped["mouth-close"] = Image.new("RGBA", size, (0, 0, 0, 0))
    grouped["mouth-close"].paste(mouth_line, (mouth_box[0], mouth_box[1]))
    preview_mouth = grouped["face"].copy()
    preview_mouth.alpha_composite(grouped["mouth-close"], (0, 0))
    preview_mouth.crop(mouth_box).convert("RGB").resize(
        ((mouth_box[2] - mouth_box[0]) * 3, (mouth_box[3] - mouth_box[1]) * 3), Image.LANCZOS
    ).save(CROPS / "cover_mouth.png")

    # Brows stay on top of the eyelid covers so a blink never hides them.
    grouped["eyebrow-l"] = layers["brow_R"]
    grouped["eyebrow-r"] = layers["brow_L"]

    mouth_parts = split_mouth_parts(grouped["mouth"])
    del grouped["mouth"]
    grouped.update(mouth_parts)

    base_order = [
        "tail", "body",
        "arm-r-upper", "arm-r-lower", "arm-r-hand",
        "arm-l-upper", "arm-l-lower", "arm-l-hand",
        "gourd", "front hair", "ear-r", "ear-l", "face",
        "braid-l", "braid-r",
        "eyelid-skin-l", "eyelid-skin-r",
        "eyewhite-l", "iris-l", "eyewhite-r", "iris-r",
        "nose", "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue", "cheek-l", "cheek-r",
        "eye-lid-l", "eye-lid-r", "mouth-close", "mouth-o",
        "eyebrow-l", "eyebrow-r",
    ]

    # Underpaint: an inset copy of the complete rest-pose picture, placed at
    # the very back.  It is invisible at rest, and fills any pixel that can
    # open between layers when the tail/braids/head move relative to the body
    # (the original split shares some pixels across layers, so a moving layer
    # can otherwise uncover white).
    rest_rgba = stack([grouped[n] for n in base_order if n not in ("eye-lid-l", "eye-lid-r")])
    rest_arr = np.asarray(rest_rgba).copy()
    # Painted back/side hair layers: copies of the rest-pose crown, placed
    # behind the front hair/ears/face.  Hidden at rest; visible as hair depth
    # when the front layers turn or the hair sways.
    hair_arr = rest_arr.copy()
    region = np.zeros(hair_arr.shape[:2], dtype=np.float32)
    region[15:395, 150:940] = 1.0
    hair_arr[..., 3] = (hair_arr[..., 3].astype(np.float32) * region).astype(np.uint8)
    grouped["hair-back"] = Image.fromarray(hair_arr.copy(), "RGBA")
    left_half = hair_arr.copy(); left_half[:, 520:, :] = 0
    right_half = hair_arr.copy(); right_half[:, :520, :] = 0
    grouped["hair-side-r"] = Image.fromarray(left_half, "RGBA")    # screen left
    grouped["hair-side-l"] = Image.fromarray(right_half, "RGBA")   # screen right
    solid = (rest_arr[..., 3] > 240).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    inset = cv2.erode(solid, kernel, iterations=1)
    # Only the joints that open under motion need underpaint; limiting it to
    # these boxes keeps the packed texture inside a 2048 page.
    region_mask = np.zeros_like(inset)
    for x0, y0, x1, y1 in ((620, 560, 1040, 1360), (200, 580, 620, 900), (150, 15, 940, 600),
                            (20, 750, 470, 1180), (540, 730, 1000, 1180)):
        region_mask[y0:y1, x0:x1] = 1
    inset &= region_mask
    rest_arr[..., 3] = (rest_arr[..., 3].astype(np.float32) * cv2.GaussianBlur(inset.astype(np.float32), (5, 5), 1.2)).astype(np.uint8)
    grouped["backdrop"] = Image.fromarray(rest_arr, "RGBA")

    insert_at = base_order.index("front hair")
    base_order[insert_at:insert_at] = ["hair-back", "hair-side-r", "hair-side-l"]
    order = ["backdrop"] + base_order

    out = PSDImage.new("RGBA", size, (0, 0, 0, 0))
    for name in order:
        image = grouped[name]
        alpha = np.asarray(image)[..., 3]
        ys, xs = np.nonzero(alpha > 0)
        assert len(xs), f"empty layer {name}"
        box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        crop = image.crop(box)
        PixelLayer.frompil(crop, out, name=name, top=box[1], left=box[0])
    out.save(OUT_PSD)

    # Dump a rig-ready reference at rest: eyes open, mouth covered/closed.
    rest = Image.new("RGBA", size, (255, 255, 255, 255))
    for name in order:
        if name in ("eye-lid-l", "eye-lid-r"):
            continue
        rest.alpha_composite(grouped[name])
    rest.convert("RGB").save(CROPS / "rig_psd_rest_preview.png")

    info = {
        "size": list(size),
        "layers_bottom_to_top": order,
        "eye_boxes": {k: list(v) for k, v in eye_boxes.items()},
        "mouth_box": list(mouth_box),
        "closed_eye_lines": {k: list(v) for k, v in eye_line.items()},
    }
    (OUT_DIR / "layer_layout.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", OUT_PSD, "layers:", len(order), "size:", size)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
