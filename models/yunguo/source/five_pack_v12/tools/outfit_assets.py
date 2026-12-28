# -*- coding: utf-8 -*-
"""Add standard hand motion and a Greet action to the rebuilt Yunguo packs.

The packs keep their own 13 expressions and 10 original motions.  This
script injects the v12 arm curves into Idle and Wave (time-scaled to each
motion), resamples every curve to 30 Hz linear frames while preserving the
original key poses and duration, duplicates the augmented Wave as the
standard ``Greet`` action, and updates the motion counts.

Run after build_outfit_natural.py:
    python tools/v5_work/outfit_assets.py
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT / "model" / "vts" / "yunguo_natural"
OUTFITS = ["yunguo", "yunguo_01", "yunguo_02", "yunguo_03", "yunguo_04"]
ARM_IDS = ["ParamArmL", "ParamArmR", "ParamArmLElbow", "ParamArmRElbow",
           "ParamArmLWrist", "ParamArmRWrist"]


def scale_segments(segments, time_scale, value_scale=1.0):
    out = []
    i = 0
    while i + 1 < len(segments):
        out.append(float(segments[i]) * time_scale)
        out.append(float(segments[i + 1]) * value_scale)
        if i + 2 < len(segments):
            out.append(0.0)  # these source arm curves are linear segments
        i += 3
    return out


def arm_curves(source_motion, target_duration):
    data = json.loads(source_motion.read_text(encoding="utf-8"))
    source_duration = float(data["Meta"]["Duration"])
    scale = target_duration / source_duration
    out = {}
    for curve in data["Curves"]:
        if curve["Id"] in ARM_IDS:
            out[curve["Id"]] = {
                "Target": "Parameter", "Id": curve["Id"],
                "Segments": scale_segments(curve["Segments"], scale),
            }
    return out


def update_counts(motion):
    curves = motion["Curves"]
    motion["Meta"]["CurveCount"] = len(curves)
    motion["Meta"]["TotalSegmentCount"] = sum(len(c["Segments"]) // 3 for c in curves)
    motion["Meta"]["TotalPointCount"] = sum(len(c["Segments"]) // 3 + 1 for c in curves)
    return motion


def resample_motion(path, fps=30.0):
    """Rewrite every linear curve as one frame per 1/fps with the same shape."""
    motion = json.loads(path.read_text(encoding="utf-8"))
    duration = float(motion["Meta"]["Duration"])
    frame_count = int(round(duration * fps))
    sample_times = [i / fps for i in range(frame_count + 1)]
    if sample_times[-1] < duration - 1e-9:
        sample_times.append(duration)
    for curve in motion["Curves"]:
        segments = curve["Segments"]
        times = [float(segments[0])]
        values = [float(segments[1])]
        index = 2
        while index < len(segments):
            kind = int(segments[index])
            if kind != 0:
                raise ValueError(f"{path.name} {curve['Id']}: unsupported segment type {kind}")
            times.append(float(segments[index + 1]))
            values.append(float(segments[index + 2]))
            index += 3

        def value_at(time):
            if time <= times[0]:
                return values[0]
            for left in range(len(times) - 1):
                if time <= times[left + 1]:
                    span = times[left + 1] - times[left]
                    if span <= 0.0:
                        return values[left + 1]
                    ratio = (time - times[left]) / span
                    return values[left] + (values[left + 1] - values[left]) * ratio
            return values[-1]

        rebuilt = [sample_times[0], value_at(sample_times[0])]
        for time in sample_times[1:]:
            rebuilt.extend((0, time, value_at(time)))
        curve["Segments"] = rebuilt
    motion["Meta"]["Fps"] = float(fps)
    update_counts(motion)
    path.write_text(json.dumps(motion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def inject_arms(target_path, source_motion):
    motion = json.loads(target_path.read_text(encoding="utf-8"))
    duration = float(motion["Meta"]["Duration"])
    arms = arm_curves(source_motion, duration)
    motion["Curves"] = [c for c in motion["Curves"] if c["Id"] not in ARM_IDS]
    motion["Curves"].extend(arms.values())
    update_counts(motion)
    target_path.write_text(json.dumps(motion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return motion


def main():
    greet_arms = BASE_DIR / "motions" / "greet.motion3.json"
    idle_arms = BASE_DIR / "motions" / "idle.motion3.json"
    preset_template = json.loads(
        (BASE_DIR / "yunguo_natural.vtube.json").read_text(encoding="utf-8"))
    for name in OUTFITS:
        runtime = ROOT / "model" / "vts" / name
        motions = runtime / "motions"
        inject_arms(motions / "idle.motion3.json", idle_arms)
        wave = inject_arms(motions / "wave.motion3.json", greet_arms)
        for motion_path in motions.glob("*.motion3.json"):
            if motion_path.name != "greet.motion3.json":
                resample_motion(motion_path)
        wave = json.loads((motions / "wave.motion3.json").read_text(encoding="utf-8"))
        # The original Wave keeps its timing and face/body curves; the new Greet
        # is the same two-hand greeting under the standard base action name.
        greet_path = motions / "greet.motion3.json"
        greet_path.write_text(json.dumps(wave, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        model3_path = runtime / f"{name}.model3.json"
        model3 = json.loads(model3_path.read_text(encoding="utf-8"))
        refs = model3["FileReferences"].setdefault("Motions", {})
        wave_entry = copy.deepcopy(refs.get("Wave", [{"File": "motions/wave.motion3.json",
                                                      "FadeInTime": 0.2, "FadeOutTime": 0.25}]))
        refs["Greet"] = wave_entry
        model3_path.write_text(json.dumps(model3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # A normal VTS package: idle animation file plus a preset so the model
        # can be opened by VTS's LastModelPath without hand-editing.
        animations = runtime / "animations"
        animations.mkdir(exist_ok=True)
        (animations / "idle.motion3.json").write_text(
            (motions / "idle.motion3.json").read_text(encoding="utf-8"), encoding="utf-8")
        preset = copy.deepcopy(preset_template)
        preset["Name"] = name
        preset["ModelID"] = hashlib.md5(name.encode("utf-8")).hexdigest()
        preset["FileReferences"]["Model"] = f"{name}.model3.json"
        preset["FileReferences"]["IdleAnimation"] = "idle.motion3.json"
        preset["FileReferences"]["IdleAnimationWhenTrackingLost"] = ""
        preset["FileReferences"]["Icon"] = ""
        (runtime / f"{name}.vtube.json").write_text(
            json.dumps(preset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(name, "idle/wave/greet arms added; motions:", len(refs), "preset written")


if __name__ == "__main__":
    main()
