# -*- coding: utf-8 -*-
"""Validate and build the five-model v12 Yunguo VTS pack."""

import hashlib
import json
import os
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
VTS = ROOT / "model" / "vts"
MODELS = ["yunguo", "yunguo_01", "yunguo_02", "yunguo_03", "yunguo_04"]
EXPECTED = {
    "yunguo": {"moc": 719232, "drawables": 34},
    "yunguo_01": {"moc": 716800, "drawables": 33},
    "yunguo_02": {"moc": 736512, "drawables": 33},
    "yunguo_03": {"moc": 737280, "drawables": 33},
    "yunguo_04": {"moc": 725696, "drawables": 33},
}
OUTPUT = ROOT / "model" / "VTS模型包_全套.zip"
README = VTS / "README_VTS.md"
ITEMS = VTS / "items"
REPORT = ROOT / "docs" / "diagnostics" / "outfits" / "package_summary.json"


def check_model(name):
    runtime = VTS / name
    model3_path = runtime / f"{name}.model3.json"
    model3 = json.loads(model3_path.read_text(encoding="utf-8"))
    refs = model3["FileReferences"]
    for key in ("Moc", "DisplayInfo", "Physics"):
        if not (runtime / refs[key]).is_file():
            raise SystemExit(f"{name}: missing {key} -> {refs[key]}")
    textures = refs["Textures"]
    if len(textures) != 1:
        raise SystemExit(f"{name}: expected one atlas, got {textures}")
    atlas_path = runtime / textures[0]
    if not atlas_path.is_file():
        raise SystemExit(f"{name}: missing atlas {textures[0]}")
    with Image.open(atlas_path) as atlas:
        if atlas.size != (4096, 4096):
            raise SystemExit(f"{name}: atlas is {atlas.size}, expected 4096x4096")

    moc_path = runtime / refs["Moc"]
    moc_bytes = moc_path.read_bytes()
    if moc_bytes[:4] != b"MOC3" or int.from_bytes(moc_bytes[4:8], "little") != 5:
        raise SystemExit(f"{name}: moc is not MOC3 v5")
    if len(moc_bytes) != EXPECTED[name]["moc"]:
        raise SystemExit(f"{name}: moc size {len(moc_bytes)} != {EXPECTED[name]['moc']}")
    if (runtime / f"{name}.2048").exists():
        raise SystemExit(f"{name}: stale 2048 atlas folder present")

    cdi3 = json.loads((runtime / refs["DisplayInfo"]).read_text(encoding="utf-8"))
    if len(cdi3.get("Parameters", [])) != 33:
        raise SystemExit(f"{name}: cdi3 declares {len(cdi3.get('Parameters', []))} parameters")
    expressions = refs.get("Expressions", [])
    motions = refs.get("Motions", {})
    if len(expressions) != 13:
        raise SystemExit(f"{name}: {len(expressions)} expressions, expected 13")
    if len(motions) != 11 or "Greet" not in motions:
        raise SystemExit(f"{name}: motions are {list(motions)}")
    for entry in expressions:
        path = runtime / entry["File"]
        if not path.is_file():
            raise SystemExit(f"{name}: missing expression {entry['File']}")
        json.loads(path.read_text(encoding="utf-8"))
    curve_count = 0
    for action, entries in motions.items():
        for entry in entries:
            path = runtime / entry["File"]
            if not path.is_file():
                raise SystemExit(f"{name}: missing motion {entry['File']}")
            motion = json.loads(path.read_text(encoding="utf-8"))
            if float(motion["Meta"]["Fps"]) != 30.0:
                raise SystemExit(f"{name}: {entry['File']} is not 30 Hz")
            curve_count += len(motion["Curves"])
            for curve in motion["Curves"]:
                segments = curve["Segments"]
                last = float(segments[0])
                index = 2
                if segments[1] is None:
                    raise SystemExit(f"{name}: {entry['File']} {curve['Id']} bad start")
                while index < len(segments):
                    if int(segments[index]) != 0:
                        raise SystemExit(f"{name}: {entry['File']} {curve['Id']} is not linear")
                    time = float(segments[index + 1])
                    if not (0.0 <= time - last <= 1.0 / 30.0 + 1e-5):
                        raise SystemExit(f"{name}: {entry['File']} {curve['Id']} frame gap {time - last}")
                    last = time
                    index += 3
                if abs(last - float(motion["Meta"]["Duration"])) > 1e-5:
                    raise SystemExit(f"{name}: {entry['File']} {curve['Id']} ends at {last}")

    animations = runtime / "animations" / "idle.motion3.json"
    preset_path = runtime / f"{name}.vtube.json"
    if not animations.is_file() or not preset_path.is_file():
        raise SystemExit(f"{name}: missing Idle animation or VTS preset")
    preset = json.loads(preset_path.read_text(encoding="utf-8"))
    if preset.get("Name") != name or preset["FileReferences"].get("Model") != f"{name}.model3.json":
        raise SystemExit(f"{name}: preset points at the wrong model")
    return {
        "name": name,
        "moc3_bytes": len(moc_bytes),
        "texture": textures[0],
        "parameters": 33,
        "expressions": len(expressions),
        "motions": len(motions),
        "motion_curves": curve_count,
        "atlas": [4096, 4096],
        "preset": preset_path.name,
        "idle_animation": True,
    }


def main():
    if not README.is_file():
        raise SystemExit("missing model/vts/README_VTS.md")
    item_paths = sorted(path for path in ITEMS.glob("*.png"))
    if len(item_paths) != 17:
        raise SystemExit(f"expected 17 item PNGs, got {len(item_paths)}")

    models = [check_model(name) for name in MODELS]

    total_entries = 0
    largest = (0, "")
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in MODELS:
            runtime = VTS / name
            for path in sorted(runtime.rglob("*")):
                if path.is_file():
                    arcname = f"{name}/{path.relative_to(runtime).as_posix()}"
                    archive.write(path, arcname)
                    total_entries += 1
                    if path.stat().st_size > largest[0]:
                        largest = (path.stat().st_size, arcname)
        for path in item_paths:
            arcname = f"items/{path.name}"
            archive.write(path, arcname)
            total_entries += 1
        archive.write(README, "README_VTS.md")
        total_entries += 1

    with zipfile.ZipFile(OUTPUT) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise SystemExit(f"zip CRC failure: {bad}")
        if len(archive.infolist()) != total_entries:
            raise SystemExit("zip entry count mismatch")
    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    report = {
        "zip": str(OUTPUT.relative_to(ROOT)).replace("\\", "/"),
        "zip_bytes": os.path.getsize(OUTPUT),
        "zip_sha256": digest,
        "entries": total_entries,
        "largest_entry": {"bytes": largest[0], "name": largest[1]},
        "items": len(item_paths),
        "models": models,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
