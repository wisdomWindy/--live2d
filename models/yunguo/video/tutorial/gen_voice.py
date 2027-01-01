# -*- coding: utf-8 -*-
"""Clone the Yun Guo style reference voice with local Fun-CosyVoice3 for tutorial narration."""
import os
import sys
import wave

import numpy as np
import soundfile as sf
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from storyboard import SCENES  # noqa: E402

FEIYU = r"D:\program\doubao\feiyu\feiyu-voice"
REPO = os.path.join(FEIYU, "vendor", "CosyVoice")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "third_party", "Matcha-TTS"))
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

MODEL_DIR = os.path.join(FEIYU, "models", "Fun-CosyVoice3-0.5B-2512")
REF_WAV = os.path.join(HERE, "..", "reference", "yunguo_ref.wav")
AUDIO_DIR = os.path.join(HERE, "audio")
TARGET_SR = 44100
REF_TEXT = "你好呀，我是云果，星布谷地的种植家！今天带你看看我的 Live2D 模型，要得嘛？"
PROMPT_PREFIX = "You are a helpful assistant.<|endofprompt|>"


def postprocess(wav, sr):
    wav = wav.astype(np.float64)
    frame = int(sr * 0.01)
    n = len(wav) // frame
    if n == 0:
        return wav
    rms = np.array([np.sqrt((wav[i * frame:(i + 1) * frame] ** 2).mean()) for i in range(n)])
    onset = None
    for i in range(2, n):
        if rms[i] > 0.02 and rms[i - 1] > 0.02 and rms[i - 2] > 0.02:
            onset = i
            break
    if onset is not None:
        wav = wav[max(0, onset * frame - int(sr * 0.03)):]
    end = None
    for i in range(n - 1, 2, -1):
        if rms[i] > 0.02 and rms[i - 1] > 0.02 and rms[i - 2] > 0.02:
            end = i
            break
    if end is not None:
        wav = wav[:min(len(wav), (end + 1) * frame + int(sr * 0.03))]
    for arr, rev in ((wav, False),):
        fi = int(sr * 0.03)
        if len(arr) > fi:
            if not rev:
                arr[:fi] *= np.linspace(0, 1, fi)
                arr[-fi:] *= np.linspace(1, 0, fi)
    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 0.97:
        wav *= 0.97 / peak
    return wav


def save_wav(path, wav, sr):
    if sr != TARGET_SR:
        import torchaudio
        res = torchaudio.transforms.Resample(orig_freq=sr, new_freq=TARGET_SR)
        wav = res(torch.from_numpy(np.asarray(wav, dtype=np.float32))).numpy()
    wav = np.asarray(wav, dtype=np.float32)
    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 0.97:
        wav = wav * (0.97 / peak)
    sf.write(path, wav, TARGET_SR, subtype="PCM_16")


def main():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    from cosyvoice.cli.cosyvoice import AutoModel
    print("loading CosyVoice3:", MODEL_DIR, flush=True)
    model = AutoModel(model_dir=MODEL_DIR)
    sr = model.sample_rate
    print("sample rate:", sr, flush=True)
    prompt_text = PROMPT_PREFIX + REF_TEXT
    total = 0.0
    for sc in SCENES:
        out = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
        if os.path.exists(out):
            with wave.open(out, "rb") as w:
                dur = w.getnframes() / w.getframerate()
            print(f"  skip {sc['id']} {dur:.2f}s", flush=True)
            total += dur
            continue
        chunks = []
        for o in model.inference_zero_shot(sc["narration"], prompt_text, REF_WAV, stream=False):
            chunks.append(o["tts_speech"].cpu())
        raw = torch.cat(chunks, dim=1).squeeze(0).numpy()
        wav = postprocess(raw, sr)
        save_wav(out, wav, sr)
        dur = len(wav) / TARGET_SR
        total += dur
        peak = float(np.max(np.abs(wav)))
        print(f"  -> {sc['id']}.wav  {dur:.2f}s  peak={peak:.3f}", flush=True)
    print(f"\nnarration total {total:.1f}s ({total/60:.2f} min)")


if __name__ == "__main__":
    main()
