# 星布谷地模型工程（Live2D + 3D）

《星布谷地》角色二创模型工程合集：分层 PSD、Cubism Editor 工程（`.cmo3`）、可导出的 VTube Studio 运行时包、换装/挂件素材、说明视频，以及 Blender / glTF 2.0 可交互 3D 角色模型。

> 二创近似形象，非官方原设；版权归各自权利人所有，仅供学习与个人创作使用（见 [LICENSE](LICENSE)）。
>
> **2027-01-01 更新**：新增 **7 分 26 秒《云果 Live2D 使用教程》**（云果风格合成音色配音、内嵌逐句字幕 + 85 条外挂 SRT），按最新 live 状态（基础版 v31：38 参数 / 35 绘制部件、13 表情、11 动作；五套独立模型 + 17 张挂件）讲解 VTube Studio 载入、面部追踪、表情动作热键、换装挂件、OBS/虚拟摄像头/Spout2 开播录屏与常见问题排查。
> - 成片：`models/yunguo/video/云果Live2D使用教程_云果配音.mp4`
> - 字幕：`models/yunguo/video/云果Live2D使用教程_云果配音.srt`
> - 图文说明：[`models/yunguo/docs/云果Live2D使用教程.md`](models/yunguo/docs/云果Live2D使用教程.md)
> - 制作工程（分镜、素材、幻灯片、配音与合成脚本）：`models/yunguo/video/tutorial/`

## 模型列表

| 角色 | 目录 | 当前内容 | 状态 |
|---|---|---|---|
| 云果（橘红毛绒小熊猫 / 种植家） | [models/yunguo/](models/yunguo/) | 官方风 v2 基础立绘 + 4 套换装 + 配饰图鉴；VTS 全量包五套（基础版 + 01 竹露园丁 / 02 苹果祭 / 03 炉边暖冬 / 04 星露夜话）均升级到 v12 标准：MOC3 v5、4096² 图集、8 Part、3 组物理、33/33 参数、13 表情、11 个 30 Hz 动作，打包为 VTS模型包_全套.zip；另有 26 参数 v12 基准 `yunguo_natural`；17 张 Item 挂件；5 分 36 秒说明视频（云果音色配音）；**3D 可交互模型**（`3d/`：Blender `.blend`、glTF 2.0 `.glb`、单文件离线 three.js 交互页 `preview.html`、四视图/动作渲染与 13.75 秒预览视频） | 五套 VTS 模型均通过 VTube Studio 1.35.10 实测（moc consistency 通过、平均物理约 60 FPS）；3D 模型 v2 57,900 三角面 / 23 骨骼 / 3 段动画，v3（`3d_v3/`）48,680 三角面 / 24 骨骼 / 4 段动画（Idle / Wave / TailWag / Walk）/ 3 张手绘贴图，GLB 回读与真实浏览器交互均校验通过 |

> **Live2D v12 基准（26 参数）**：`models/yunguo/yunguo_natural/` — **34 个 ArtMesh、7110 顶点、12080 三角形、13 Warp / 5 Rotation**、4096×4096 图集、**26/26 参数全部绑定**、**8 个 Part**、3 组物理（VTS 60.008 FPS）、9 个表情、8 组动作（30 Hz）；含独立眼睑皮肤层、后发/侧发层、口腔/舌齿四层 + 小圆口/张口多口型、**整臂单网格 + 肩/肘/腕三层嵌套权重 Warp** 与 IK 烘焙。说明见 [V12_完整结构交付说明](models/yunguo/docs/V12_完整结构交付说明.md)，一键包 `models/yunguo/VTS模型包_云果_v12.zip`，可编辑源与脚本在 `models/yunguo/source/natural_v12/`。
>
> **2026-12-28 修订**：转头改为头骨/耳/发几乎不动、五官在脸内移动（0.62×），鼻子额外视差（0.72×），身体横移跟随降到 ±0.25°/±0.18°；两条手臂的绑定都改成整臂连续权重 Warp（肩/肘/腕满量程 55°/32°/28°，20×16 网格），Greet 改为**双手挥手**：画面左侧手臂抬到肩/脸侧（肩 8.5 / 肘 5.9），画面右侧手臂抬到胸前（肩 6.8 / 肘 3.6，位于尾巴前方可见），两只手腕反向、错开半拍各摆 3 次；动作采样从 12 Hz 提到 30 Hz。并修复抬手时出现“四只手”：补洞底层不再包含双臂，尾巴图层里旧手的毛边/描线被移除并用 ShiftMap 补全被手臂遮住的尾毛。VTS 1.35.10 实测 34 ArtMesh、moc consistency 通过、物理 60.008 FPS。
>
> **2026-12-28 全量五套统一到 v12 标准**：`yunguo`（基础版）与 `yunguo_01–04`（四套换装）全部重建为 **33/33 参数、34/33 个 ArtMesh、8 Part、3 组物理、4096² 图集、13 表情、11 个 30 Hz 动作（含双手挥手 Greet）**，MOC3 均为 v5，物理实测 59.975–60.008 FPS。四套换装为长袖/斗篷/尾巴收窄了手臂最大角度，并保留各自的头脸/嘴部兼容处理；详见 [服装模型标准同步说明](models/yunguo/docs/服装模型标准同步说明.md) 与 [VTS 使用说明](models/yunguo/docs/VTS_使用说明.md)。五套标准运行时、更新后的 [VTS模型包_全套.zip](models/yunguo/VTS模型包_全套.zip)、实机拼版 `models/yunguo/docs/screenshots/v12_five_models_vts_greet.png`、诊断 `models/yunguo/docs/diagnostics/outfits/` 与源文件 `models/yunguo/source/five_pack_v12/` 均已同步。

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

- 大文件直接走 Git（当前单个模型/源文件均 < 20 MB，全量压缩包约 34 MB，无需 Git LFS）。
- 每个角色目录自带 README 与 VTS 使用说明，根目录只维护模型索引。

## 云果模型快速入口

- **Live2D v12 基准（26 参数）**：`models/yunguo/yunguo_natural/yunguo_natural.model3.json`；一键包 `models/yunguo/VTS模型包_云果_v12.zip`；说明 `models/yunguo/docs/V12_完整结构交付说明.md`；测试截图 `models/yunguo/docs/screenshots/v12_natural_vts_live.png`；源 PSD / cmo3 / 构建脚本 `models/yunguo/source/natural_v12/`。
- **五套 v12 标准全量包（33 参数、含 Greet）**：`models/yunguo/yunguo/`、`yunguo_01–04/`；说明 [服装模型标准同步说明](models/yunguo/docs/服装模型标准同步说明.md)、[VTS 使用说明](models/yunguo/docs/VTS_使用说明.md)、[参数表](models/yunguo/docs/参数表.md)；实机拼版 `models/yunguo/docs/screenshots/v12_five_models_vts_greet.png`；诊断 `models/yunguo/docs/diagnostics/outfits/`；源文件 `models/yunguo/source/five_pack_v12/`。
- VTS 模型入口（5 套）：`models/yunguo/yunguo/yunguo.model3.json`（基础版）、`models/yunguo/yunguo_01/yunguo_01.model3.json`（竹露园丁）、`models/yunguo/yunguo_02/yunguo_02.model3.json`（苹果祭）、`models/yunguo/yunguo_03/yunguo_03.model3.json`（炉边暖冬）、`models/yunguo/yunguo_04/yunguo_04.model3.json`（星露夜话）
- VTS 一键压缩包：`models/yunguo/VTS模型包_全套.zip`
- VTS 使用说明：`models/yunguo/docs/VTS_使用说明.md`
- 使用教程（**最新，2027-01-01**）：`models/yunguo/video/云果Live2D使用教程_云果配音.mp4`（7 分 26 秒，外挂字幕 `.srt` 同目录）；图文说明 [`models/yunguo/docs/云果Live2D使用教程.md`](models/yunguo/docs/云果Live2D使用教程.md)；工程脚本 `models/yunguo/video/tutorial/`
- 旧版模型说明视频（2026-12-28，v12 状态存档，未入库）：`models/yunguo/video/云果Live2D模型说明_云果配音.mp4`（外挂字幕 `.srt` 同目录）
- 3D 交互预览（离线单文件，双击打开）：`models/yunguo/3d/preview.html`（可旋转缩放、切换 `Idle` / `Wave` / `TailWag`、自动旋转、显示骨骼）
- 3D 模型文件：`models/yunguo/3d/yunguo_3d.blend`（Blender 5.0 工程）、`models/yunguo/3d/glb/yunguo_3d.glb`（glTF 2.0，23 骨骼 / 3 段动画 / 57,900 三角面）
- 3D 预览视频：`models/yunguo/3d/renders/yunguo_3d_preview.mp4`（13.75 秒）；四视图：`models/yunguo/3d/renders/turnaround.png`
- 3D 说明文档：`models/yunguo/docs/3D模型说明.md`
- **3D v3 官方对齐商业流程版（最新）**：`models/yunguo/3d_v3/` — `preview.html`（离线交互：Idle / Wave / TailWag / Walk / 自动旋转 / 骨骼 / 重置）、`glb/yunguo_3d_v3.glb`（glTF 2.0，24 骨骼 / 4 段动画 / 48,680 三角面 / 3 张手绘贴图）、`yunguo_3d_v3.blend`、`renders/yunguo_3d_v3_preview.mp4`（15.08 秒）、`process_sheet.png`（六格流程证据板）；说明见 `models/yunguo/docs/3D模型_v3_官方对齐与商业流程说明.md`。v2 保留在 `3d/`。
