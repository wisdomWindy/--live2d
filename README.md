# 星布谷地 Live2D 模型工程

《星布谷地》角色二创 Live2D 模型工程合集：分层 PSD、Cubism Editor 工程（`.cmo3`）、可导出的 VTube Studio 运行时包、换装/挂件素材与说明视频。

> 二创近似形象，非官方原设；版权归各自权利人所有，仅供学习与个人创作使用（见 [LICENSE](LICENSE)）。

## 模型列表

| 角色 | 目录 | 当前内容 | 状态 |
|---|---|---|---|
| 云果（橘红毛绒小熊猫 / 种植家） | [`models/yunguo/`](models/yunguo/) | 官方风 v2 基础立绘 + 4 套换装 + 配饰图鉴；5 套分层 PSD / `.cmo3`；VTS 基础版模型包（`.moc3`、2048 图集、5 表情、3 动作、17 张 Item 挂件）；4 分 37 秒说明视频（云果音色配音） | 导出链路已打通；参数→变形器关键帧绑定、物理、01–04 moc3 待补齐 |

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
├── video/                    # （可选）说明视频工程：成片、字幕、旁白、幻灯片与脚本
└── tools/                    # 拆分/校验/组装脚本
```

- 大文件直接走 Git（当前单文件均 < 20 MB，无需 Git LFS）。
- 每个角色目录自带 README 与 VTS 使用说明，根目录只维护模型索引。

## 云果模型快速入口

- VTS 模型入口：`models/yunguo/model/vts/yunguo/yunguo.model3.json`
- VTS 使用说明：`models/yunguo/docs/VTS_使用说明.md`
- 说明视频：`models/yunguo/video/云果Live2D模型说明_云果配音.mp4`（外挂字幕 `.srt` 同目录）