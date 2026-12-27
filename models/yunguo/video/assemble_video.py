# -*- coding: utf-8 -*-
"""成片合成：分镜幻灯片 + 云果配音 + 底部字幕，逐段编码后 concat。

输出：yunguolive2d/video/云果Live2D模型说明_云果配音.mp4
1920x1080 / 30fps / H.264 / AAC 44.1kHz 单声道。
"""
import os
import sys
import wave
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

_TUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TUT)
from storyboard import SCENES, VIDEO_W, VIDEO_H, FPS  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO_DIR = os.path.join(_TUT, "audio")
SLIDE_DIR = os.path.join(_TUT, "slides")
WORK_DIR = os.path.join(_TUT, "build", "segments")
OUT = os.path.join(_TUT, "云果Live2D模型说明_云果配音.mp4")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
TAIL_PAD = 0.6
SUB_COLOR = (255, 250, 242)
SUB_SHADOW = (70, 45, 30)


def wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / w.getframerate()


NO_LINE_START = "，。；：、！？）》」』”’…,.;:!?)"


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for ch in text:
        if not cur:
            cur = ch
            continue
        if draw.textbbox((0, 0), cur + ch, font=fnt)[2] > max_w:
            if ch in NO_LINE_START:
                cur += ch
                lines.append(cur)
                cur = ""
            else:
                lines.append(cur)
                cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def make_subtitle_png(narration, out_png):
    img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f_sub = ImageFont.truetype(FONT_REG, 31)
    lines = wrap(d, narration, f_sub, VIDEO_W - 200)
    line_h = 42
    total_h = len(lines) * line_h
    y0 = VIDEO_H - 40 - total_h
    bar = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.rounded_rectangle((80, y0 - 18, VIDEO_W - 80, VIDEO_H - 24), 20, fill=(74, 48, 32, 205))
    img = Image.alpha_composite(img, bar)
    d = ImageDraw.Draw(img)
    y = y0
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=f_sub)
        w = bb[2] - bb[0]
        x = (VIDEO_W - w) / 2
        d.text((x + 2, y + 2), ln, font=f_sub, fill=SUB_SHADOW)
        d.text((x, y), ln, font=f_sub, fill=SUB_COLOR)
        y += line_h
    img.save(out_png, "PNG")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + r.stderr.decode("utf-8", "ignore")[-2000:])


def encode_segment(sc, dur, seg_mp4):
    slide = os.path.join(SLIDE_DIR, f"{sc['id']}.png")
    audio = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
    sub_png = os.path.join(WORK_DIR, f"{sc['id']}_sub.png")
    make_subtitle_png(sc["narration"], sub_png)

    vf = (
        f"[0:v]scale={VIDEO_W}:{VIDEO_H}:force_original_aspect_ratio=decrease,"
        f"pad={VIDEO_W}:{VIDEO_H}:(ow-iw)/2:(oh-ih)/2:color=0xfff3e2[bg];"
        f"[bg][1:v]overlay=0:0[v]"
    )
    cmd = [
        FFMPEG, "-y",
        "-loop", "1", "-i", slide,
        "-i", sub_png,
        "-i", audio,
        "-filter_complex", vf,
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-t", str(dur),
        "-c:a", "aac", "-ar", "44100", "-ac", "1", "-b:a", "128k",
        "-shortest", seg_mp4,
    ]
    run(cmd)


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    segments, total = [], 0.0
    for sc in SCENES:
        audio = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
        if not os.path.exists(audio):
            raise FileNotFoundError(audio)
        dur = wav_duration(audio) + TAIL_PAD
        total += dur
        seg_mp4 = os.path.join(WORK_DIR, f"{sc['id']}.mp4")
        encode_segment(sc, dur, seg_mp4)
        segments.append(seg_mp4)
        print(f"  段 {sc['id']} 时长 {dur:.2f}s")

    list_file = os.path.join(WORK_DIR, "concat.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for s in segments:
            f.write(f"file '{s}'\n")

    cmd = [
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", list_file,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-ar", "44100", "-ac", "1", "-b:a", "128k",
        OUT,
    ]
    run(cmd)
    print(f"\n成片：{OUT}")
    print(f"总时长 {total:.1f}s（{total/60:.2f} min）")


if __name__ == "__main__":
    main()