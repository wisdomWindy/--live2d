# 星布谷地模型工程（Live2D + 3D）

《星布谷地》角色二创模型工程合集：分层 PSD、Cubism Editor 工程（`.cmo3`）、可导出的 VTube Studio 运行时包、换装/挂件素材、说明视频，以及 Blender / glTF 2.0 可交互 3D 角色模型。

> 二创近似形象，非官方原设；版权归各自权利人所有，仅供学习与个人创作使用（见 [LICENSE](LICENSE)）。

## 模型列表

| 角色 | 目录 | 当前内容 | 状态 |
|---|---|---|---|
| 云果（橘红毛绒小熊猫 / 种植家） | [models/yunguo/](models/yunguo/) | 官方风 v2 基础立绘 + 4 套换装 + 配饰图鉴；5 套分层 PSD / .cmo3；VTS 全套模型包（基础版 + 01 竹露园丁 / 02 苹果祭 / 03 炉边暖冬 / 04 星露夜话，共 5 套 moc3、各自 2048 图集、13 个表情、10 组动作、17 张 Item 挂件，打包为 VTS模型包_全套.zip）；5 分 36 秒说明视频（云果音色配音）；**3D 可交互模型**（`3d/`：Blender `.blend`、glTF 2.0 `.glb`、单文件离线 three.js 交互页 `preview.html`、四视图/动作渲染与 13.75 秒预览视频） | 5 套全部 27/27 参数关键帧绑定完成，均可载入 VTS；物理（physics3）未生成；3D 模型 v2 57,900 三角面 / 23 骨骼 / 3 段动画，v3（`3d_v3/`）48,680 三角面 / 24 骨骼 / 4 段动画（Idle / Wave / TailWag / Walk）/ 3 张手绘贴图，GLB 回读与真实浏览器交互均校验通过 |

> **最新 Live2D 版（v12 完整结构）**：`models/yunguo/yunguo_natural/` — 38 个 ArtMesh、4096×4096 图集、**26/26 参数全部绑定**、**8 个 Part**、3 组物理（VTS 60 FPS）、9 个表情、8 组动作；含独立眼睑皮肤层、后发/侧发层、口腔/舌齿四层 + 小圆口/张口多口型、上臂/前臂/手掌三关节与 IK 烘焙。说明见 [V12_完整结构交付说明](models/yunguo/docs/V12_完整结构交付说明.md)，一键包 `models/yunguo/VTS模型包_云果_v12.zip`，可编辑源与脚本在 `models/yunguo/source/natural_v12/`。**2026-12-28 转头修订**：头骨/耳朵/头发几乎不动，眼睛、眼睑、嘴、眉毛在脸内移动（0.62×），鼻子额外视差（0.72×），前发 0.40×；身体横移跟随降到 ±0.25°/±0.18°，读起来是脸内五官转向而非整头横移。

## 目录结构约定（新增角色时沿用）

每个角色一个独立顶层目录，放在 `models/<角色拼音>/` 下，结构与云果保持一致：

```
models/<角色>/
├── README.md                 # 角色形象设定、校正记录、各交付物索引
├── docs/                     # 设定文档、图层拆分表、参数表、VTS 使用说明、校验截图、换装/参考图
├── model/
│   ├── <角色>_layers.psd      # 基础立绘分层 PSD
│   ├── <角色>.cmo3            # Cubism Editor 工程（基础版）
│   ├── parts/                # 逐层导出的透明 PNG
│   ├── outfits/              # 换装：各套 PSD / cmo3 / parts
│   ├── textures/             # 立绘与表情贴图
│   └── vts/                  # VTube Studio 运行时包：<角色>/（model3+moc3+图集+expressions+motions）与 items/
├── 3d/                       # （可选）3D 可交互模型：.blend / glb/ / preview.html / textures/ / renders/
├── video/                    # （可选）说明视频工程：成片、字幕、旁白、幻灯片与脚本
└── tools/                    # 拆分/校验/组装脚本
```

- 大文件直接走 Git（当前单文件均 < 20 MB，无需 Git LFS）。
- 每个角色目录自带 README 与 VTS 使用说明，根目录只维护模型索引。

## 云果模型快速入口

- **Live2D v12 自然绑定版（最新，推荐）**：`models/yunguo/yunguo_natural/yunguo_natural.model3.json`；一键包 `models/yunguo/VTS模型包_云果_v12.zip`；说明 `models/yunguo/docs/V12_完整结构交付说明.md`；测试截图 `models/yunguo/docs/screenshots/v12_natural_vts_live.png`；源 PSD / cmo3 / 构建脚本 `models/yunguo/source/natural_v12/`。
- VTS 模型入口（5 套）：`models/yunguo/yunguo/yunguo.model3.json`（基础版）、`models/yunguo/yunguo_01/yunguo_01.model3.json`（竹露园丁）、`models/yunguo/yunguo_02/yunguo_02.model3.json`（苹果祭）、`models/yunguo/yunguo_03/yunguo_03.model3.json`（炉边暖冬）、`models/yunguo/yunguo_04/yunguo_04.model3.json`（星露夜话）
- VTS 一键压缩包：`models/yunguo/VTS模型包_全套.zip`
- VTS 使用说明：`models/yunguo/docs/VTS_使用说明.md`
- 说明视频：`models/yunguo/video/云果Live2D模型说明_云果配音.mp4`（外挂字幕 `.srt` 同目录）
- 3D 交互预览（离线单文件，双击打开）：`models/yunguo/3d/preview.html`（可旋转缩放、切换 `Idle` / `Wave` / `TailWag`、自动旋转、显示骨骼）
- 3D 模型文件：`models/yunguo/3d/yunguo_3d.blend`（Blender 5.0 工程）、`models/yunguo/3d/glb/yunguo_3d.glb`（glTF 2.0，23 骨骼 / 3 段动画 / 57,900 三角面）
- 3D 预览视频：`models/yunguo/3d/renders/yunguo_3d_preview.mp4`（13.75 秒）；四视图：`models/yunguo/3d/renders/turnaround.png`
- 3D 说明文档：`models/yunguo/docs/3D模型说明.md`
- **3D v3 官方对齐商业流程版（最新）**：`models/yunguo/3d_v3/` — `preview.html`（离线交互：Idle / Wave / TailWag / Walk / 自动旋转 / 骨骼 / 重置）、`glb/yunguo_3d_v3.glb`（glTF 2.0，24 骨骼 / 4 段动画 / 48,680 三角面 / 3 张手绘贴图）、`yunguo_3d_v3.blend`、`renders/yunguo_3d_v3_preview.mp4`（15.08 秒）、`process_sheet.png`（六格流程证据板）；说明见 `models/yunguo/docs/3D模型_v3_官方对齐与商业流程说明.md`。v2 保留在 `3d/`。
