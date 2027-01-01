# -*- coding: utf-8 -*-
"""Stage 2.5 QC: 在不绑定的前提下，用 model/parts 的最终分层模拟各表情/状态，检查分层是否完整干净。

输出 work/art/qc_states.png （脸部放大拼图）与 work/art/qc_full_rest.png
Run: python tools/art/qc_states.py
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PARTS = os.path.join(ROOT, "model", "parts")
ART = os.path.join(ROOT, "work", "art")

# 与 prepare_layers.ORDER 相同（底 -> 顶）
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

HIDDEN_REST = {"eyelid-skin-r", "eyelid-skin-l", "mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue",
               "mouth-o"}


def load_parts():
    parts = {}
    for n in ORDER:
        p = os.path.join(PARTS, n + ".png")
        parts[n] = np.array(Image.open(p).convert("RGBA")).astype(np.float32)
    return parts


def composite(parts, visible=None, hidden=None, shifts=None):
    """visible: 只显示这些（None=除 hidden 外全部）；shifts: {name: (dx,dy)} 整层平移（用于测试层是否完整）。"""
    hidden = set(hidden or ())
    H, W = parts["face"].shape[:2]
    out = np.zeros((H, W, 4), np.float32)
    for n in ORDER:
        if visible is not None and n not in visible:
            continue
        if n in hidden:
            continue
        lay = parts[n]
        dx, dy = (shifts or {}).get(n, (0, 0))
        if dx or dy:
            lay = np.roll(np.roll(lay, dy, axis=0), dx, axis=1)
        a = lay[..., 3:4] / 255.0
        dst_rgb = out[..., :3] * out[..., 3:4] / 255.0
        out_rgb = lay[..., :3] * a + dst_rgb * (1 - a)
        out_a = lay[..., 3:4] + out[..., 3:4] * (1 - a)
        out[..., :3] = np.where(out_a > 0, out_rgb * 255.0 / np.maximum(out_a, 1e-6), 0)
        out[..., 3:4] = out_a
    rgb = np.clip(out[..., :3], 0, 255).astype(np.uint8)
    a = np.clip(out[..., 3], 0, 255).astype(np.uint8)
    white = Image.new("RGB", (W, H), (255, 255, 255))
    im = Image.fromarray(np.dstack([rgb, a]), "RGBA")
    white.paste(im, (0, 0), im)
    return white


def main():
    P = load_parts()
    h, w = P["face"].shape[:2]
    states = []
    # 1 rest
    states.append(("rest", composite(P, hidden=HIDDEN_REST)))
    # 眨眼各状态（EyeOpen 1.00/0.75/0.50/0.25/0.00、EyeSmile）由 tools/build_mianduoli.py 的
    # checks/01_blink_sheet.png、03c_eye_smile_sheet.png 直接渲染 moc3 检查；这里只做静态分层状态。
    # 2 mouth open
    states.append(("mouth-open", composite(P, hidden=HIDDEN_REST - {"mouth-skin", "mouth-inner", "mouth-teeth", "mouth-tongue"} | {"mouth-close", "mouth-o"})))
    # 5 mouth o
    states.append(("mouth-o", composite(P, hidden=(HIDDEN_REST - {"mouth-o"}) | {"mouth-close"})))
    # 6 iris look left/right/up/down
    for nm, sh in (("look-left", (-12, 0)), ("look-right", (12, 0)), ("look-up", (0, -8)), ("look-down", (0, 8))):
        states.append((nm, composite(P, hidden=HIDDEN_REST, shifts={"iris-r": sh, "eye-hl-r": sh, "iris-l": sh, "eye-hl-l": sh})))
    # 7 brows up/down
    states.append(("brow-up", composite(P, hidden=HIDDEN_REST, shifts={"eyebrow-r": (0, -7), "eyebrow-l": (0, -7)})))
    states.append(("brow-down", composite(P, hidden=HIDDEN_REST, shifts={"eyebrow-r": (0, 5), "eyebrow-l": (0, 5)})))
    # 8 cheek stronger (duplicate cheek layer twice)
    P2 = {k: v.copy() for k, v in P.items()}
    P2["cheek-r"] = np.clip(P2["cheek-r"] * np.array([1, 1, 1, 2.0], np.float32), 0, 255)
    P2["cheek-l"] = np.clip(P2["cheek-l"] * np.array([1, 1, 1, 2.0], np.float32), 0, 255)
    states.append(("blush-x2", composite(P2, hidden=HIDDEN_REST)))

    box = (440, 400, 950, 720)
    scale = 0.72
    cw, ch = int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale)
    cols = 4
    rows = (len(states) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * (ch + 26)), (245, 245, 245))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for i, (nm, im) in enumerate(states):
        x, y = (i % cols) * cw, (i // cols) * (ch + 26)
        sheet.paste(im.crop(box).resize((cw, ch), Image.LANCZOS), (x, y + 22))
        d.text((x + 6, y + 4), nm, fill=(20, 20, 20))
    sheet.save(os.path.join(ART, "qc_states.png"))
    states[0][1].save(os.path.join(ART, "qc_full_rest.png"))
    # also save full-body blink/open for review
    full_sheet = Image.new("RGB", (3 * (w // 3) + 20, h // 3), (255, 255, 255))
    for i, idx in enumerate((0, 1, 2)):
        full_sheet.paste(states[idx][1].resize((w // 3, h // 3), Image.LANCZOS), (i * (w // 3 + 10), 0))
    full_sheet.save(os.path.join(ART, "qc_full_three.png"))
    print("saved qc_states.png, qc_full_rest.png, qc_full_three.png")


if __name__ == "__main__":
    main()