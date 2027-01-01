# 云果（yunguo）Live2D 模型

本目录保留云果 VTube Studio 运行时模型、可编辑源与说明文档。

## VTS 模型（`model/vts/`）

| 模型 | 版本 | 入口 |
| --- | --- | --- |
| 基础版 | v31 | `model/vts/yunguo/yunguo.model3.json` |
| 01 竹露园丁 | v31 绑定对齐 | `model/vts/yunguo_01/yunguo_01.model3.json` |
| 02 苹果祭 | v31 绑定对齐 | `model/vts/yunguo_02/yunguo_02.model3.json` |
| 03 炉边暖冬 | v31 绑定对齐 | `model/vts/yunguo_03/yunguo_03.model3.json` |
| 04 星露夜话 | v31 绑定对齐 | `model/vts/yunguo_04/yunguo_04.model3.json` |

- 五套统一为 38 个参数、35 个 drawable、8 Part、13 个表情、11 个动作、待机动画与物理配置。
- 闭眼：上睫毛下移 + 眼眶剪裁，闭眼线落在下眼睑；眉层深色点已清理；视线行程 ±13 px / ±8.5 px。
- `model/vts/items/` 为 17 张共享挂件；`model/vts/<模型>/source/` 保留 `.cmo3` 与分层 `.psd`。
- VTS 安装、热键与表情/动作说明见 `model/vts/README_VTS.md`，其余设计文档见 `docs/`。

## 3D 模型

- `3d/`：3D 模型 v2 交付（保留自旧仓库）。
- `3d_v3/`：3D 模型 v3 官方对齐版交付（保留自旧仓库）。
