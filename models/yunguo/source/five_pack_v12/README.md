# 云果五套 VTS 模型 · v12 标准源文件

本目录是 `models/yunguo/yunguo/` 与 `yunguo_01–04/` 五套最终运行时的可编辑源和构建脚本，2026-12-28 同步。

## 文件

| 文件 | 说明 |
|---|---|
| `yunguo.cmo3` | 基础版（33 参数，保留旧包 13 个表情的 7 个额外控制，含小葫芦） |
| `yunguo_01.cmo3` – `yunguo_04.cmo3` | 四套换装的可编辑 rig 工程（各 33 参数） |
| `yunguo_natural_layers.psd` | 基础版复用的 v12 标准分层 PSD（34 层，含眼睑皮肤、后发/侧发、口腔四层与小圆口） |
| `yunguo_01_natural_layers.psd` – `yunguo_04_natural_layers.psd` | 四套换装标准化分层 PSD（每套 33 层） |
| `tools/` | 生成这些 PSD、cmo3、动作与压缩包的脚本 |
| `ik_bake_report.json` | v12 基准的 IK 烘焙记录 |

`yunguo_natural_layers.psd` 与 `source/natural_v12/` 中的同名文件内容相同；Git 按内容去重，不会重复占用对象体积。

## 脚本

- `prepare_outfit_layers.py`（依赖 `prepare_layers.py`）：从原始换装 PSD 生成标准化的 33 层 PSD；`build_yunguo_natural.py` 是 v12 rig，`build_outfit_natural.py` 复用它在五套模型上构建，并绑定 7 个额外参数。
- `outfit_assets.py`：注入 Idle/Wave 手臂曲线、复制增强后的 Wave 为 Greet、把全部动作曲线重采样为 30 Hz，并写入 `animations/` 与 `.vtube.json`。
- `package_standard.py`：校验 5 套模型（MOC3 v5、4096² 图集、33 参数、13 表情、11 动作、30 Hz 曲线、预设）并打包。
- `add_vts_assets.py`、`arm_ik.py`：v12 基准的 VTS 预设/动作与 IK 烘焙辅助。

这些脚本是为工程根目录布局编写的，期望：

- 脚本位于 `<工程根>/tools/v5_work/`；
- 标准化 PSD 位于 `<工程根>/model/v5/`；
- 运行时位于 `<工程根>/model/vts/<name>/`；
- 原始换装 PSD 位于 `<工程根>/model/outfits/outfit0X/`。

在 GitHub 整理仓库中复跑时，请把本目录的 PSD/cmo3 与脚本放回上述相对布局，并准备 Al2d 依赖（`AL2D_ROOT` / `PYTHONPATH` / `AL2D_CONFIG`、JDK 24、`UMAMO_MOC_VERSION=V50`）。完整命令与每套参数、手臂角度、VTS 实测见 [`../../docs/服装模型标准同步说明.md`](../../docs/服装模型标准同步说明.md)。

## 与运行时的对应

- 运行时：`models/yunguo/yunguo/`、`models/yunguo/yunguo_01–04/`。
- 全量包：`models/yunguo/VTS模型包_全套.zip`（5 套运行时 + 17 个 Item PNG + `README_VTS.md`）。
- 基准 `yunguo_natural`（26 参数、9 表情、8 动作）未改变，仍在 `models/yunguo/yunguo_natural/` 与 `models/yunguo/VTS模型包_云果_v12.zip`。
