# 星布谷地模型工程（Live2D + 3D）

《星布谷地》角色二创模型仓库，按角色独立目录存放：`yunguo/`（云果）与 `mianduoli/`（绵朵莉）。

> 二创近似形象，非官方原设；版权归各自权利人所有，仅供学习与个人创作使用（见 [LICENSE](LICENSE)）。

## 目录结构

```
.
├── yunguo/
│   ├── model/vts/          # 云果 VTube Studio 模型（5 套）+ items 挂件 + README_VTS.md
│   ├── docs/               # 云果 Live2D / 3D 说明文档（Markdown）
│   ├── 3d/                 # 云果 3D 模型 v2（旧仓库保留交付）
│   └── 3d_v3/              # 云果 3D 模型 v3 官方对齐版（旧仓库保留交付）
└── mianduoli/
    ├── model/              # 绵朵莉分层 PSD / cmo3 / parts / outfits + vts 运行时（5 套）
    ├── tools/              # 绵朵莉 Al2d 构建脚本与内置工具链
    ├── refs/               # 绵朵莉官方参考图
    ├── 交付说明.md          # 绵朵莉交付清单、规格、检查索引与重建命令
    └── 商业级Live2D模型工作流.md
```

## 云果（yunguo）

- VTS 运行时入口（`yunguo/model/vts/`）：
  - `yunguo/yunguo.model3.json` — 基础版 **v31**（38 参数、35 drawable、13 表情、11 动作）
  - `yunguo_01/yunguo_01.model3.json` — 01 竹露园丁（v31 绑定对齐）
  - `yunguo_02/yunguo_02.model3.json` — 02 苹果祭（v31 绑定对齐）
  - `yunguo_03/yunguo_03.model3.json` — 03 炉边暖冬（v31 绑定对齐）
  - `yunguo_04/yunguo_04.model3.json` — 04 星露夜话（v31 绑定对齐）
  - `items/` — 17 张共享挂件 PNG
- 四套换装已与基础版 v31 对齐：标准 38 参数、上睫毛下移 + 眼眶剪裁闭眼、眉层清点、视线行程 ±13 px / ±8.5 px，13 表情与 11 动作共享资产一致。
- 每套 `model/vts/<模型>/source/` 保留可编辑 `.cmo3` 与分层 `.psd`。
- 3D 交付保留在 `yunguo/3d/` 与 `yunguo/3d_v3/`。
- 说明：`yunguo/model/vts/README_VTS.md`、`yunguo/docs/`。

## 绵朵莉（mianduoli）

- VTS 运行时入口（`mianduoli/model/vts/`）：
  - `mianduoli/mianduoli.model3.json` — 基础版
  - `mianduoli_sakura/` 樱茶和风、`mianduoli_starry/` 星夜魔法、`mianduoli_winter/` 雪绒冬日、`mianduoli_strawberry/` 草莓甜心
- 可编辑源：`mianduoli/model/mianduoli_layers.psd`、`mianduoli.cmo3`、`parts/` 及 `outfits/<name>/` 四套换装 PSD/PNG。
- 完整规格、质检索引与重建命令见 [mianduoli/交付说明.md](mianduoli/交付说明.md)。

## 未入库内容说明

为保证仓库体积与 GitHub 单文件 100 MB 限制，各角色目录下的开发中间产物未入库：`work/`、`checks/`、`docs/diagnostics/`、`reference/` / `refs` 原始抽帧、`tools/` 构建缓存、`video/` 教程工程，以及 313 MB 的 `绵朵莉Live2D交付包.zip`。这些文件仍保留在本地工程中。
