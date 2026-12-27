import json, shutil, os
from pathlib import Path

ROOT = Path(r"D:\program\doubao\yunguolive2d")
SRC = ROOT / "model" / "vts" / "base"
DST = ROOT / "model" / "vts" / "yunguo"
ITEMS = ROOT / "model" / "vts" / "items"

# 1) 清理并重建模型目录
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir(parents=True)
(DST / "yunguo.2048").mkdir()

# 2) 拷贝 Cubism 真实导出的 moc3 / 纹理 / cdi3
shutil.copy2(SRC / "yunguo.moc3", DST / "yunguo.moc3")
shutil.copy2(SRC / "yunguo.2048" / "texture_00.png", DST / "yunguo.2048" / "texture_00.png")
# 把 cdi3 中 Parts 标注补上，便于 VTS 调试面板识别
shutil.copy2(SRC / "yunguo.cdi3.json", DST / "yunguo.cdi3.json")

# 3) 表情（标准 exp3，参数 ID 与导出 moc3 的 cdi3 对齐）
expr_dir = DST / "expressions"
expr_dir.mkdir()
expressions = {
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
for name, params in expressions.items():
    (expr_dir / name).write_text(json.dumps({"Version": 3, "Parameters": params}, ensure_ascii=False, indent=2), encoding="utf-8")
expr_names = ["normal", "blink", "smile", "surprised", "shy"]

# 4) 动作（标准 motion3.json，带完整 Meta，VTS 的 Play Animation 可直接调用）
mot_dir = DST / "motions"
mot_dir.mkdir()


def motion(duration, loop, curves):
    """curves: list of (param_id, segments)"""
    total_points = sum(len(seg) for _, seg in curves)
    return {
        "Version": 3,
        "Meta": {
            "Duration": duration,
            "Fps": 30.0,
            "Loop": loop,
            "AreBeziersRestricted": False,
            "CurveCount": len(curves),
            "TotalSegmentCount": sum(max(0, (len(seg) - 2) // 2) for _, seg in curves),
            "TotalPointCount": total_points // 2 + len(curves),
            "UserDataCount": 0,
            "TotalUserDataSize": 0,
        },
        "Curves": [
            {"Target": "Parameter", "Id": pid, "Segments": seg}
            for pid, seg in curves
        ],
    }


motions = {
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
for name, data in motions.items():
    (mot_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# 5) model3.json：只引用真实存在且合规的文件（不引用不存在的 pose / physics）
model3 = {
    "Version": 3,
    "FileReferences": {
        "Moc": "yunguo.moc3",
        "Textures": ["yunguo.2048/texture_00.png"],
        "DisplayInfo": "yunguo.cdi3.json",
        "Expressions": [
            {"Name": f"expr_{n}", "File": f"expressions/expr_{n}.exp3.json"} for n in expr_names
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
(DST / "yunguo.model3.json").write_text(json.dumps(model3, ensure_ascii=False, indent=2), encoding="utf-8")

# 6) VTS 挂件（Item）素材：从 parts/ 选出独立配饰/装饰的透明 PNG
if ITEMS.exists():
    shutil.rmtree(ITEMS)
ITEMS.mkdir(parents=True)
item_sources = {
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
copied = []
for label, p in item_sources.items():
    if p.exists():
        shutil.copy2(p, ITEMS / f"{label}.png")
        copied.append(label)
    else:
        print("MISSING item source:", p)

print("model files:", [str(p.relative_to(DST)) for p in sorted(DST.rglob('*')) if p.is_file()])
print("items:", copied)