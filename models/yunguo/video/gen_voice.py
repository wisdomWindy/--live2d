# -*- coding: utf-8 -*-
"""用本地 Fun-CosyVoice3-0.5B 零样本克隆「云果音色」参考音频，为各分镜合成旁白。

参考音色：video/reference/yunguo_ref.wav（由在线文生音频按云果角色描述生成：软糯清甜少女音、略带腼腆、轻微川味，F0≈329Hz）。
输出：video/audio/<scene_id>.wav（44.1kHz / 单声道 / PCM_16）。
每句采样两次，按电平、静音、高频伪影分选最优一条；首尾淡入淡出防爆音。
"""
import os
import sys
import wave

import numpy as np
import soundfile as sf
import torch  # noqa: F401

_TUT = os.path.dirname(os.path.abspath(__file__))
_FEiyu = r"D:\program\doubao\feiyu\feiyu-voice"
_REPO = os.path.join(_FEiyu, "vendor", "CosyVoice")
sys.path.insert(0, _REPO)
sys.path.insert(0, os.path.join(_REPO, "third_party", "Matcha-TTS"))
sys.path.insert(0, _TUT)
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

from storyboard import SCENES  # noqa: E402

MODEL_DIR = os.path.join(_FEiyu, "models", "Fun-CosyVoice3-0.5B-2512")
REF_WAV = os.path.join(_TUT, "reference", "yunguo_ref.wav")
AUDIO_DIR = os.path.join(_TUT, "audio")
TARGET_SR = 44100
REF_TEXT = "你好呀，我是云果，星布谷地的种植家！今天带你看看我的 Live2D 模型，要得嘛？"
PROMPT_PREFIX = "You are a helpful assistant.<|endofprompt|>"

TRIALS = 1  # 前两段已各采 2 条择优；其余段单次采样以节省时间（已生成文件自动跳过）
RMS_THRESH = 0.02
FRAME_MS = 10
PAD_MS = 30
FADE_IN_MS = 30
FADE_OUT_MS = 30
PEAK_FLOOR = 0.12
RMS_FLOOR = 0.025
SILENT_CEIL = 0.55


def postprocess(wav, sr):
    wav = wav.astype(np.float64)
    frame = int(sr * FRAME_MS / 1000)
    n = len(wav) // frame
    if n == 0:
        return wav
    rms = np.array([np.sqrt((wav[i * frame:(i + 1) * frame] ** 2).mean()) for i in range(n)])
    onset = None
    for i in range(2, n):
        if rms[i] > RMS_THRESH and rms[i - 1] > RMS_THRESH and rms[i - 2] > RMS_THRESH:
            onset = i
            break
    if onset is not None:
        start = max(0, onset * frame - int(sr * PAD_MS / 1000))
        wav = wav[start:]
    end = None
    for i in range(n - 1, 2, -1):
        if rms[i] > RMS_THRESH and rms[i - 1] > RMS_THRESH and rms[i - 2] > RMS_THRESH:
            end = i
            break
    if end is not None:
        stop = min(len(wav), (end + 1) * frame + int(sr * PAD_MS / 1000))
        wav = wav[:stop]

    fi = int(sr * FADE_IN_MS / 1000)
    if fi > 1 and len(wav) > fi:
        wav[:fi] *= np.linspace(0.0, 1.0, fi)
    fo = int(sr * FADE_OUT_MS / 1000)
    if fo > 1 and len(wav) > fo:
        wav[-fo:] *= np.linspace(1.0, 0.0, fo)

    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 0.97:
        wav = wav * (0.97 / peak)
    return wav


def metrics(wav, sr):
    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    rms = float(np.sqrt((wav ** 2).mean())) if wav.size else 0.0
    frame = int(sr * 0.01)
    n = len(wav) // frame
    rmsf = np.array([np.sqrt((wav[i * frame:(i + 1) * frame] ** 2).mean()) for i in range(n)])
    silent = float((rmsf < 0.01).mean())
    N = 1 << int(np.log2(len(wav)))
    x = wav[:N] - wav[:N].mean()
    x *= np.hanning(N)
    sp = np.abs(np.fft.rfft(x))
    frq = np.fft.rfftfreq(N, 1 / sr)
    tot = sp.sum() + 1e-12
    hf8 = float(sp[frq >= 8000].sum() / tot * 100)
    return {"dur": len(wav) / sr, "peak": peak, "rms": rms, "silent": silent, "hf8": hf8}


def quality_score(m):
    score = 0.0
    if m["peak"] < PEAK_FLOOR:
        score += (PEAK_FLOOR - m["peak"]) * 20
    if m["rms"] < RMS_FLOOR:
        score += (RMS_FLOOR - m["rms"]) * 30
    if m["silent"] > SILENT_CEIL:
        score += (m["silent"] - SILENT_CEIL) * 30
    if m["hf8"] > 7.0:
        score += (m["hf8"] - 7.0) * 1.5
    return score


def to_target_sr(wav, sr):
    if sr == TARGET_SR:
        return wav.astype(np.float32)
    import torchaudio
    res = torchaudio.transforms.Resample(orig_freq=sr, new_freq=TARGET_SR)
    return res(torch.from_numpy(np.asarray(wav, dtype=np.float32))).numpy()


def save_wav(path, wav, sr):
    wav = to_target_sr(wav, sr)
    peak = float(np.max(np.abs(wav))) if wav.size else 0.0
    if peak > 0.97:
        wav = wav * (0.97 / peak)
    sf.write(path, wav, TARGET_SR, subtype="PCM_16")


def main():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    from cosyvoice.cli.cosyvoice import AutoModel
    print("加载 CosyVoice3：", MODEL_DIR, flush=True)
    model = AutoModel(model_dir=MODEL_DIR)
    sr = model.sample_rate
    print(f"输出采样率：{sr} | trials={TRIALS}", flush=True)

    prompt_text = PROMPT_PREFIX + REF_TEXT
    durations = {}
    for sc in SCENES:
        out = os.path.join(AUDIO_DIR, f"{sc['id']}.wav")
        if os.path.exists(out):
            with wave.open(out, "rb") as w:
                durations[sc["id"]] = w.getnframes() / w.getframerate()
            print(f"  跳过已存在 {sc['id']}.wav  {durations[sc['id']]:.2f}s", flush=True)
            continue

        best = None
        for t in range(TRIALS):
            chunks = []
            for o in model.inference_zero_shot(sc["narration"], prompt_text, REF_WAV, stream=False):
                chunks.append(o["tts_speech"].cpu())
            raw = torch.cat(chunks, dim=1).squeeze(0).numpy()
            wav = postprocess(np.asarray(raw, dtype=np.float32), sr)
            m = metrics(wav, sr)
            score = quality_score(m)
            print(f"  [{sc['id']}.t{t}] {m['dur']:.2f}s peak={m['peak']:.3f} "
                  f"rms={m['rms']:.4f} silent={m['silent']:.0f}% score={score:.2f}", flush=True)
            if best is None or score < best[0]:
                best = (score, wav)

        _, wav = best
        save_wav(out, wav, sr)
        durations[sc["id"]] = len(wav) / TARGET_SR
        print(f"  -> 选中 {sc['id']}.wav  {durations[sc['id']]:.2f}s", flush=True)

    total = sum(durations.values())
    print(f"\n旁白合计 {total:.1f}s（{total/60:.2f} min）")
    for k, v in durations.items():
        print(f"  {k}: {v:.2f}s")


if __name__ == "__main__":
    main()