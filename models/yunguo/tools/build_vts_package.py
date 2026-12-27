"""把 Cubism Editor 真实导出的 moc3 / 图集 / cdi3 组装为 VTube Studio 可加载的模型包。

输入（由 Cubism Editor 5.3.05 FREE 按“导出设置 → SDK 4.2 / SDK 输出类型”逐套导出）：
    model/vts/_raw/outfit01/yunguo_01.moc3
    model/vts/_raw/outfit01/yunguo_01.2048/texture_00.png
    model/vts/_raw/outfit01/yunguo_01.cdi3.json
    ... outfit02 / outfit03 / outfit04 同理

输出：
    model/vts/yunguo/            基础版（已存在，本脚本只校验，不覆盖）
    model/vts/yunguo_01/         竹露园丁
    model/vts/yunguo_02/         苹果祭
    model/vts/yunguo_03/         炉边暖冬
    model/vts/yunguo_04/         星露夜话
    model/vts/items/             17 张配饰挂件透明 PNG
    model/VTS模型包_全套.zip      5 套模型 + items + README_VTS.md
"""
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(r"D:\program\doubao\yunguolive2d")
VTS = ROOT / "model" / "vts"
RAW = VTS / "_raw"
ITEMS = VTS / "items"
DOC = ROOT / "docs" / "VTS_使用说明.md"
ZIP_PATH = ROOT / "model" / "VTS模型包_全套.zip"

OUTFITS = [
    ("01", "竹露园丁"),
    ("02", "苹果祭"),
    ("03", "炉边暖冬"),
    ("04", "星露夜话"),
]
EXPR_NAMES = ["normal", "blink", "smile", "surprised", "shy"]

EXPRESSIONS = {
    "expr_normal.exp3.json": [
        {"Id": "ParamEyeLOpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.3, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.2, "Blend": "Overwrite"},
    ],
    "expr_blink.exp3.json": [
        {"Id": "ParamEyeLOpen", "Value": 0.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.0, "Blend": "Overwrite"},
    ],
    "expr_smile.exp3.json": [
        {"Id": "ParamEyeLOpen", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.8, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 0.5, "Blend": "Overwrite"},
        {"Id": "ParamCheek", "Value": 0.6, "Blend": "Overwrite"},
    ],
    "expr_surprised.exp3.json": [
        {"Id": "ParamEyeLOpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthOpenY", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": -0.3, "Blend": "Overwrite"},
        {"Id": "ParamBrowLY", "Value": 0.5, "Blend": "Overwrite"},
        {"Id": "ParamBrowRY", "Value": 0.5, "Blend": "Overwrite"},
    ],
    "expr_shy.exp3.json": [
        {"Id": "ParamEyeLOpen", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamEyeROpen", "Value": 0.55, "Blend": "Overwrite"},
        {"Id": "ParamCheek", "Value": 1.0, "Blend": "Overwrite"},
        {"Id": "ParamMouthForm", "Value": 0.3, "Blend": "Overwrite"},
        {"Id": "ParamAngleZ", "Value": -6.0, "Blend": "Overwrite"},
    ],
}


def motion(duration, loop, curves):
    """curves: list of (param_id, segments)"""
    return {
        "Version": 3,
        "Meta": {
            "Duration": duration,
            "Fps": 30.0,
            "Loop": loop,
            "AreBeziersRestricted": False,
            "CurveCount": len(curves),
            "TotalSegmentCount": sum(max(0, (len(seg) - 2) // 2) for _, seg in curves),
            "TotalPointCount": sum(len(seg) for _, seg in curves) // 2 + len(curves),
            "UserDataCount": 0,
            "TotalUserDataSize": 0,
        },
        "Curves": [
            {"Target": "Parameter", "Id": pid, "Segments": seg}
            for pid, seg in curves
        ],
    }


MOTIONS = {
    # 待机呼吸：3 秒循环
    "idle.motion3.json": motion(3.0, True, [
        ("ParamBreath", [0, 0.5, 0, 1.5, 1.0, 0, 3.0, 0.5]),
        ("ParamBodyAngleX", [0, 0, 0, 1.5, 0.8, 0, 3.0, 0]),
        ("ParamBodyAngleY", [0, 0, 0, 1.5, 0.3, 0, 3.0, 0]),
    ]),
    # 摇头：2 秒
    "shake_head.motion3.json": motion(2.0, False, [
        ("ParamAngleZ", [0, 0, 0, 0.4, 0, 8, 0.8, -8, 0, 1.2, 8, 0, 1.6, -6, 0, 2.0, 0]),
    ]),
    # 点头 / 拍身体：2 秒
    "tap_body.motion3.json": motion(2.0, False, [
        ("ParamAngleY", [0, 0, 0, 0.3, 0, 6, 0.6, -4, 0, 0.9, 6, 0, 1.2, -2, 0, 2.0, 0]),
        ("ParamMouthOpenY", [0, 0.3, 0, 0.5, 1.0, 0, 1.2, 0.5, 0, 2.0, 0.3]),
    ]),
}

ITEM_SOURCES = {
    # 基础版自带挂件
    "葫芦挂件": ROOT / "model" / "parts" / "gourd.png",
    # 01 竹露园丁
    "草帽": ROOT / "model" / "outfits" / "outfit01" / "parts" / "hat_straw.png",
    "叶子发夹": ROOT / "model" / "outfits" / "outfit01" / "parts" / "leaf_clip.png",
    "小披肩": ROOT / "model" / "outfits" / "outfit01" / "parts" / "cape.png",
    "工具包": ROOT / "model" / "outfits" / "outfit01" / "parts" / "toolbag.png",
    # 02 苹果祭
    "狐狸面具": ROOT / "model" / "outfits" / "outfit02" / "parts" / "fox_mask.png",
    "苹果发夹": ROOT / "model" / "outfits" / "outfit02" / "parts" / "apple_clip.png",
    "糖果袋": ROOT / "model" / "outfits" / "outfit02" / "parts" / "candy_bag.png",
    "铃铛绳": ROOT / "model" / "outfits" / "outfit02" / "parts" / "bell_cord.png",
    # 03 炉边暖冬
    "围巾": ROOT / "model" / "outfits" / "outfit03" / "parts" / "scarf.png",
    "松果左": ROOT / "model" / "outfits" / "outfit03" / "parts" / "pinecone_L.png",
    "松果右": ROOT / "model" / "outfits" / "outfit03" / "parts" / "pinecone_R.png",
    "耳罩毛球左": ROOT / "model" / "outfits" / "outfit03" / "parts" / "earpom_L.png",
    "耳罩毛球右": ROOT / "model" / "outfits" / "outfit03" / "parts" / "earpom_R.png",
    # 04 星露夜话
    "月亮发簪": ROOT / "model" / "outfits" / "outfit04" / "parts" / "moon_hairpin.png",
    "灯笼": ROOT / "model" / "outfits" / "outfit04" / "parts" / "lantern.png",
    "尾巴光环": ROOT / "model" / "outfits" / "outfit04" / "parts" / "tail_ring.png",
}


def build_common_assets(dst: Path, key: str):
    """写表情、动作与 model3.json（model3.json 引用 key.moc3 / key.2048 / key.cdi3.json）。"""
    expr_dir = dst / "expressions"
    expr_dir.mkdir()
    for name, params in EXPRESSIONS.items():
        (expr_dir / name).write_text(
            json.dumps({"Version": 3, "Parameters": params}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    mot_dir = dst / "motions"
    mot_dir.mkdir()
    for name, data in MOTIONS.items():
        (mot_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    model3 = {
        "Version": 3,
        "FileReferences": {
            "Moc": f"{key}.moc3",
            "Textures": [f"{key}.2048/texture_00.png"],
            "DisplayInfo": f"{key}.cdi3.json",
            "Expressions": [
                {"Name": f"expr_{n}", "File": f"expressions/expr_{n}.exp3.json"} for n in EXPR_NAMES
            ],
            "Motions": {
                "Idle": [{"File": "motions/idle.motion3.json", "FadeInTime": 0.4, "FadeOutTime": 0.4}],
                "TapBody": [{"File": "motions/tap_body.motion3.json", "FadeInTime": 0.2, "FadeOutTime": 0.2}],
                "ShakeHead": [{"File": "motions/shake_head.motion3.json", "FadeInTime": 0.2, "FadeOutTime": 0.2}],
            },
        },
        "Groups": [
            {"Name": "Face", "Ids": ["ParamAngleX", "ParamAngleY", "ParamAngleZ"]},
            {"Name": "EyeL", "Ids": ["ParamEyeLOpen", "ParamEyeLSmile", "ParamEyeBallX", "ParamEyeBallY"]},
            {"Name": "EyeR", "Ids": ["ParamEyeROpen", "ParamEyeRSmile", "ParamEyeBallX", "ParamEyeBallY"]},
            {"Name": "Brow", "Ids": ["ParamBrowLY", "ParamBrowRY", "ParamBrowLAngle", "ParamBrowRAngle"]},
            {"Name": "Mouth", "Ids": ["ParamMouthOpenY", "ParamMouthForm"]},
            {"Name": "Body", "Ids": ["ParamBodyAngleX", "ParamBodyAngleY", "ParamBodyAngleZ", "ParamBreath", "ParamCheek"]},
        ],
        "HitAreas": [
            {"Id": "HitAreaHead", "Name": "Head"},
            {"Id": "HitAreaBody", "Name": "Body"},
        ],
        "Layout": {"CenterX": 0.0, "CenterY": 0.0, "Width": 1.4, "Height": 1.6},
    }
    (dst / f"{key}.model3.json").write_text(json.dumps(model3, ensure_ascii=False, indent=2), encoding="utf-8")


def build_outfit(num: str, title: str):
    key = f"yunguo_{num}"
    src = RAW / f"outfit{num}"
    src_moc = src / f"{key}.moc3"
    src_tex = src / f"{key}.2048" / "texture_00.png"
    src_cdi = src / f"{key}.cdi3.json"
    for p in (src_moc, src_tex, src_cdi):
        if not p.exists():
            raise FileNotFoundError(f"缺少 Cubism 原始导出文件: {p}")
    if src_moc.read_bytes()[:5] != b"MOC3\x04":
        raise ValueError(f"{src_moc} 不是 MOC3 v4（SDK 4.2）导出，请重新检查导出设置")

    dst = VTS / key
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    (dst / f"{key}.2048").mkdir()
    shutil.copy2(src_moc, dst / f"{key}.moc3")
    shutil.copy2(src_tex, dst / f"{key}.2048" / "texture_00.png")
    shutil.copy2(src_cdi, dst / f"{key}.cdi3.json")
    build_common_assets(dst, key)
    print(f"[OK] {key} ({title}): {sum(1 for p in dst.rglob('*') if p.is_file())} files, "
          f"moc3={src_moc.stat().st_size} B, atlas={src_tex.stat().st_size} B")
    return dst


def build_items():
    if ITEMS.exists():
        shutil.rmtree(ITEMS)
    ITEMS.mkdir(parents=True)
    copied = []
    for label, p in ITEM_SOURCES.items():
        if p.exists():
            shutil.copy2(p, ITEMS / f"{label}.png")
            copied.append(label)
        else:
            print("MISSING item source:", p)
    print(f"[OK] items: {len(copied)} 张 -> {ITEMS}")
    return copied


def validate_model_dir(d: Path, key: str):
    m3 = json.loads((d / f"{key}.model3.json").read_text(encoding="utf-8"))
    refs = m3["FileReferences"]
    needed = [d / refs["Moc"], d / refs["DisplayInfo"]]
    needed += [d / t for t in refs["Textures"]]
    needed += [d / e["File"] for e in refs["Expressions"]]
    for group in refs["Motions"].values():
        needed += [d / m["File"] for m in group]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise FileNotFoundError(f"{key} 缺少引用文件: {missing}")
    if (d / refs["Moc"]).read_bytes()[:5] != b"MOC3\x04":
        raise ValueError(f"{key} moc3 不是 v4")
    return len(needed)


def build_zip():
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    model_dirs = ["yunguo"] + [f"yunguo_{n}" for n, _ in OUTFITS]
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for dname in model_dirs:
            d = VTS / dname
            for p in sorted(d.rglob("*")):
                if p.is_file():
                    z.write(p, f"{dname}/{p.relative_to(d).as_posix()}")
        for p in sorted(ITEMS.glob("*.png")):
            z.write(p, f"items/{p.name}")
        if DOC.exists():
            z.write(DOC, "README_VTS.md")
    with zipfile.ZipFile(ZIP_PATH) as z:
        bad = z.testzip()
        names = z.namelist()
    if bad:
        raise ValueError(f"zip 校验失败: {bad}")
    print(f"[OK] zip: {ZIP_PATH} ({ZIP_PATH.stat().st_size} B, {len(names)} files)")


def main():
    # 基础版（已存在）只校验
    base = VTS / "yunguo"
    n = validate_model_dir(base, "yunguo")
    print(f"[BASE OK] yunguo: {n} referenced files")

    for num, title in OUTFITS:
        dst = build_outfit(num, title)
        n = validate_model_dir(dst, f"yunguo_{num}")
        print(f"       validate: {n} referenced files OK")

    build_items()
    build_zip()


if __name__ == "__main__":
    main()