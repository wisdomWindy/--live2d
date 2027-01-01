# -*- coding: utf-8 -*-
"""Assemble the Yun Guo Live2D tutorial: slides + cloned voice + timed subtitle cues."""
import os
import re
import subprocess
import sys
import wave

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from storyboard import SCENES, VIDEO_W, VIDEO_H, FPS  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
AUDIO_DIR = os.path.join(HERE, "audio")
SLIDE_DIR = os.path.join(HERE, "slides")
WORK_DIR = os.path.join(HERE, "build")
SUB_DIR = os.path.join(WORK_DIR, "subs")
SEG_DIR = os.path.join(WORK_DIR, "segments")
OUT_DIR = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.path.join(OUT_DIR, "云果Live2D使用教程_云果配音.mp4")
SRT = os.path.join(OUT_DIR, "云果Live2D使用教程_云果配音.srt")

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
TAIL_PAD = 0.7
SUB_FONT = 28
SUB_COLOR = (255, 250, 242)
SUB_SHADOW = (60, 38, 24)


def wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / w.getframerate()


def split_cues(text, max_len=38):
    sents = re.findall(r"[^。！？；]+[。！？；]?", text)
    cues = []
    for s in sents:
        s = s.strip()
        if not s:
            continue
        if len(s) <= max_len:
            cues.append(s)
            continue
        parts = re.split(r"(?<=[，、：])", s)
        cur = ""
        for p in parts:
            if not p:
                continue
            if len(cur) + len(p) <= max_len:
                cur += p
            else:
                if cur:
                    cues.append(cur.strip())
                cur = p
        if cur:
            cues.append(cur.strip())
    return cues


def cue_times(text, dur):
    cues = split_cues(text)
    total_w = sum(max(1, len(c)) for c in cues)
    t = 0.0
    out = []
    for c in cues:
        d = dur * max(1, len(c)) / total_w
        out.append((c, round(t, 3), round(t + d, 3)))
        t += d
    return out


def make_sub_png(text, out_png):
    img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT_REG, SUB_FONT)
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    bar_h = 62
    y0 = VIDEO_H - 22 - bar_h
    bar = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.rounded_rectangle((max(80, (VIDEO_W - tw) // 2 - 36), y0, min(VIDEO_W - 80, (VIDEO_W + tw) // 2 + 36), y0 + bar_h),
                         22, fill=(70, 45, 30, 208))
    img = Image.alpha_composite(img, bar)
    d = ImageDraw.Draw(img)
    x = (VIDEO_W - tw) / 2
    y = y0 + (bar_h - (bb[3] - bb[1])) / 2 - bb[1]
    d.text((x + 2, y + 2), text, font=f, fill=SUB_SHADOW)
    d.text((x, y), text, font=f, fill=SUB_COLOR)
    img.save(out_png, "PNG")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + r.stderr.decode("utf-8", "ignore")[-3000:])


def fmt_srt_t(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def encode_scene(sc, dur, voice_dur):
    slide = os.path.join(SLIDE_DIR, f"{sc['id']}.png")
    audio = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
    cues = cue_times(sc["narration"], voice_dur)
    sub_files = []
    for i, (txt, s, e) in enumerate(cues):
        sp = os.path.join(SUB_DIR, f"{sc['id']}_{i:02d}.png")
        make_sub_png(txt, sp)
        sub_files.append(sp)

    cmd = [FFMPEG, "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", slide]
    for sp in sub_files:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", sp]
    cmd += ["-i", audio]
    nsub = len(sub_files)
    filters = []
    prev = "[0:v]"
    for i, (txt, s, e) in enumerate(cues):
        outl = f"[v{i}]"
        filters.append(f"{prev}[{i + 1}:v]overlay=0:0:enable='between(t,{s:.3f},{e:.3f})'{outl}")
        prev = outl
    audio_idx = nsub + 1
    seg = os.path.join(SEG_DIR, f"{sc['id']}.mp4")
    cmd += ["-filter_complex", ";".join(filters), "-map", prev, "-map", f"{audio_idx}:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-r", str(FPS), "-t", f"{dur:.3f}",
            "-c:a", "aac", "-ar", "44100", "-ac", "1", "-b:a", "128k", seg]
    run(cmd)
    return seg, cues


def main():
    os.makedirs(SUB_DIR, exist_ok=True)
    os.makedirs(SEG_DIR, exist_ok=True)
    segments = []
    srt_lines = []
    total = 0.0
    srt_idx = 1
    for sc in SCENES:
        audio = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
        if not os.path.exists(audio):
            raise FileNotFoundError(audio)
        vdur = wav_duration(audio)
        dur = vdur + TAIL_PAD
        seg, cues = encode_scene(sc, dur, vdur)
        segments.append(seg)
        for txt, s, e in cues:
            srt_lines.append(f"{srt_idx}\n{fmt_srt_t(total + s)} --> {fmt_srt_t(total + e)}\n{txt}\n")
            srt_idx += 1
        print(f"{sc['id']}: voice {vdur:.2f}s + pad -> {dur:.2f}s, cues={len(cues)}", flush=True)
        total += dur

    list_file = os.path.join(WORK_DIR, "concat.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for s in segments:
            f.write(f"file '{s}'\n")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", list_file,
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-ar", "44100", "-ac", "1", "-b:a", "128k", "-movflags", "+faststart", OUT])
    with open(SRT, "w", encoding="utf-8") as f:
        f.write("\n".join(srt_lines))
    print(f"\nvideo -> {OUT}\nsrt   -> {SRT}\ntotal {total:.1f}s ({total/60:.2f} min), cues={srt_idx-1}")


if __name__ == "__main__":
    main()
