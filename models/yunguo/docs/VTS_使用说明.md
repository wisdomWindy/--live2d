# 云果 VTube Studio 模型包说明（全套 5 套造型）

> **2026-12-28 · v12 完整结构交付（当前最终版，优先使用）**：`model/vts/yunguo_natural/` 为 **34 个 ArtMesh**、4096 图集、26/26 参数全部绑定、8 个 Part、3 组物理；含眼睑皮肤层、后发/侧发层、口腔/舌齿四层与 o/a 多口型、**整臂单网格 + 肩/肘/腕三层嵌套权重 Warp**、30 Hz 动作与**双手自然挥手**（已修复抬手时的旧手重影/四只手问题）。VTS 1.35.10 实测加载、34 ArtMesh、moc consistency 与 **60.008 FPS** 物理通过。详见 `docs/V12_完整结构交付说明.md`。

> **2026-12-28 · v8 全参数绑定版（历史）**：v8 为 25 个 ArtMesh、22/22 参数绑定，已被后续版本取代；记录见 `docs/V8_全参数绑定说明.md`。

> **2026-12-28 · v7 深度绑定版（历史）**：v7 为 22 个 ArtMesh、4096 图集、16/20 参数实际绑定、3 组物理，已被 v8 取代；记录见 `docs/V7_自然绑定说明.md`。

> **2026-12-28 · v6 自然绑定版（历史）**：v6 为 20 个 ArtMesh、2048 图集、13 个实际绑定参数、2 组物理，已被 v7 取代；记录见 `docs/V6_自然绑定说明.md`。下文第 0–4 节为更早的 5 套换装/历史版本说明。

更新时间：2026-12-28

## 0. 2026-12-28 最新状态（优先阅读）

- **参数关键帧已补齐 4 套**：outfit01 / outfit02 / outfit03 / outfit04 在 Cubism Editor 5.3.05 FREE 内完成全部 **27/27 参数 → 变形器关键帧**绑定，并逐套重新导出 SDK 4.2 / Cubism 4.2 的 MOC3 v4：
  - yunguo_01.moc3：26,048 B，27/27（verify_01 通过）
  - yunguo_02.moc3：26,112 B，27/27（verify_02 通过）
  - yunguo_03.moc3：31,680 B，27/27（verify_03 通过，无缺失项）
  - yunguo_04.moc3：27,136 B，27/27（verify_04 通过）
- **已重建交付**：model/vts/yunguo_01–04/ 与 model/VTS模型包_全套.zip（17,432,900 B，78 文件）已同步上述最新 moc3。
- **已全部完成**：5 套模型（基础版 + outfit01–04）均已在 Cubism Editor 5.3.05 FREE 内完成 27/27 个标准参数关键帧绑定并导出 SDK 4.2 moc3，VTS 包与 zip 已同步更新。已知限制：FREE 版每个变形器最多 2 个参数，部分对称参数（如左右眼、左右眉）为单侧位移或共用变形器近似；5 套模型均未生成 physics3 物理。
- **换装方式**：VTS 单模型只读一个 moc3，换装仍通过模型列表切换 yunguo_01–04，挂件为 items/ 独立 PNG。
- **工程目录**：model/outfits/outfit01–04/yunguo_0X.cmo3 为各自工程；当前 v12 的验证结果见 `docs/diagnostics/v5_natural/summary.json`（旧版临时工作目录与验证文件已清理）。



## 1. 这一版交付了什么

- **5 套可直接载入 VTube Studio 的 Live2D 模型**（全部由 Live2D Cubism Editor 5.3.05 FREE 真实导出：`导出运行时文件 → 导出为 moc3 文件`，输出版本「适用于 SDK 4.2 / Cubism 4.2」，输出类型 SDK，MOC3 头均为 `MOC3 v4`）：

| 模型目录 | 造型 | 部件数 | 纹理图集 | moc3 大小 | 入口文件 |
|---|---|---|---|---|---|
| `model/vts/yunguo/` | 基础版（官方毛绒狐 v2） | 21 | 2048×2048 RGBA | 20,352 B | `yunguo.model3.json` |
| `model/vts/yunguo_01/` | 01 竹露园丁 | 24 | 2048×2048 RGBA | 14,848 B | `yunguo_01.model3.json` |
| `model/vts/yunguo_02/` | 02 苹果祭 | 26 | 2048×2048 RGBA | 15,424 B | `yunguo_02.model3.json` |
| `model/vts/yunguo_03/` | 03 炉边暖冬 | 27 | 2048×2048 RGBA | 15,680 B | `yunguo_03.model3.json` |
| `model/vts/yunguo_04/` | 04 星露夜话 | 27 | 2048×2048 RGBA | 15,680 B | `yunguo_04.model3.json` |

- **每个模型目录都是自包含的 VTS 运行时包**（以 `yunguo_01/` 为例）：
  - `yunguo_01.moc3`：Cubism 导出的模型本体（MOC3 v4）
  - `yunguo_01.2048/texture_00.png`：Cubism 自动排布的 2048×2048 单张图集（FREE 版限 1 张纹理，每套 24–27 个部件全部排入）
  - `yunguo_01.cdi3.json`：Cubism 导出的显示信息（每套均含 27 个参数：角度 X/Y/Z、左/右眼开合、左/右眼微笑、眼珠 X/Y、眉、嘴、脸颊、身体旋转 X/Y/Z、呼吸、头发摆动等）
  - `yunguo_01.model3.json`：VTS 读取的入口文件，引用本目录的 moc3、图集、cdi3，并挂接 5 个表情（`expressions/expr_*.exp3.json`）与 3 个动作（`motions/*.motion3.json`，带标准 `Meta` 块）
  - `expressions/`：`expr_normal / expr_blink / expr_smile / expr_surprised / expr_shy` 共 5 个表情文件（5 套模型共用同一套参数定义）
  - `motions/`：`idle / tap_body / shake_head` 共 3 个动作文件（5 套模型共用同一套参数定义）
- **Cubism 工程**：`model/yunguo.cmo3` 与 `model/outfits/outfit01–04/yunguo_0X.cmo3` 均已在 FREE 版内新建 2048 纹理集、保存并导出：基础版 5,811,133 B，01 6,220,305 B，02 6,618,666 B，03 6,792,050 B，04 6,815,397 B。
- **VTS 挂件（Item）素材**：`model/vts/items/` 共 17 张透明底 PNG，来自 v2 各套拆分部件的独立配饰：葫芦挂件、草帽、叶子发夹、小披肩、工具包、狐狸面具、苹果发夹、糖果袋、铃铛绳、围巾、松果左/右、耳罩毛球左/右、月亮发簪、灯笼、尾巴光环。可在 VTS 里作为独立 Item 加载、绑定跟随模型、用热键显隐。
- **一键压缩包**：`model/VTS模型包_全套.zip`（内含 `yunguo/`、`yunguo_01/`、`yunguo_02/`、`yunguo_03/`、`yunguo_04/`、`items/` 与本说明 `README_VTS.md`）。旧的 `VTS模型包_基础版.zip` 已被全套包取代并清理。

## 2. 在 VTube Studio 里使用

> 本机未安装 VTube Studio，以下路径按 VTS 常规目录给出；功能尚未经 VTS 实机载入验证（5 套 moc3 均已由 Cubism 正常导出，并已校验 MOC3 v4 头、2048 图集与 model3.json 全部引用文件存在）。

1. **安装 VTS**：Steam 搜索 VTube Studio（基础版免费）安装并启动一次，让它生成模型目录。
2. **放入模型**：把 `model/vts/` 下的 5 个模型文件夹 **整文件夹** 复制到 VTS 的模型目录（不要只拷单个文件，`*.2048/`、`expressions/`、`motions/` 需与入口 json 保持相对位置）：
   - Steam 库 → 右键 VTube Studio → 管理 → 浏览本地文件 → `VTube Studio_Data\StreamingAssets\Models\`
   - 或 `文档\VTube Studio\Models\`
3. **扫描并载入**：VTS 左侧「模型（Models）」面板 → 刷新/扫描 → 模型列表会出现 5 个条目：`yunguo`（基础版）、`yunguo_01`（竹露园丁）、`yunguo_02`（苹果祭）、`yunguo_03`（炉边暖冬）、`yunguo_04`（星露夜话），分别对应各自目录下的 `.model3.json`。点击缩略图即可切换。
4. **换装（01–04）**：VTS 一个模型只认一个 `.moc3`，换装的做法是「每套服装一个独立模型」，在模型列表点不同缩略图切换；也可以在 VTS 设置 → 快捷键（Hotkeys）里给「加载指定模型」绑定不同按键，实现一键换装。
5. **换装饰（Items）**：VTS 左侧「Items」→ 加载自定义 Item（透明 PNG），选 `items/` 里的配饰图；在 Item 设置里可绑定到模型跟随/调整位置，并设为 Item Scene 后用热键一键显隐。各挂件对应造型：葫芦挂件=基础版；草帽/叶子发夹/小披肩/工具包=01；狐狸面具/苹果发夹/糖果袋/铃铛绳=02；围巾/松果左·右/耳罩毛球左·右=03；月亮发簪/灯笼/尾巴光环=04。
6. **表情**：VTS 设置 → 快捷键 → Expressions，给 `expr_normal / expr_blink / expr_smile / expr_surprised / expr_shy / expr_angry / expr_sad / expr_wink / expr_sleepy / expr_think / expr_excited / expr_pout / expr_curious` 按需绑键。
7. **动作**：VTS 设置 → 快捷键 → Animations，给 `Idle / TapBody / ShakeHead / Wave / Nod / AngryShake / Dance / Yawn / LookAround / Excited` 按需绑键播放。
8. **摄像头追踪**：在 VTS 摄像头设置里开启 face tracking，角度/眼/嘴参数会由 VTS 自动写入。

## 3. 当前限制（如实说明）

- **五套模型均已完成 27/27 参数关键帧绑定**：角度 X/Y/Z、左右眼开合/微笑、眼珠 X/Y、左右眉、嘴、脸颊、身体角度、呼吸、头发前后摆动均已写入 moc3，摄像头追踪、表情与动作可驱动外观变化。
- **FREE 版限制**：每个变形器最多绑定 2 个参数，左右眼、左右眉等对称参数目前为单侧位移或共用变形器近似，并非左右完全独立；5 套均未生成 `physics3.json` 物理（FREE 版不导出物理），耳朵/尾巴/辫子/头发不会随重力或惯性自动摆动。
- **换装方式**：VTS 不支持在同一个模型内实时替换 moc3，切换 01–04 造型需从模型列表加载对应模型（不是模型内服装滑杆）。
- **挂件是独立 PNG**：`items/` 为静态透明图，位置/缩放需在 VTS Item 面板手动对齐；不是已经绑定到模型部件上的换装贴图。
- **未实机验证**：本机未安装 VTube Studio，5 套 moc3 均已由 Cubism 正常导出，并已校验 MOC3 v4 头、2048 图集与 model3.json 全部引用文件存在；13 个表情与 10 组动作均按标准 exp3/motion3 格式生成并校验参数 ID、时间轴单调性与 Meta 计数。

## 4. 复现脚本

- `tools/build_vts_package.py`：把 Cubism 导出的 `model/vts/_raw/outfit01–04/` 组装成 `model/vts/yunguo_01–04/`（含 `model3.json`、表情、动作），校验基础版并打包 `model/VTS模型包_全套.zip`；表情与动作定义统一在 `tools/vts_assets.py`（13 个表情 + 10 组动作），修改后可直接重写五套模型的 `expressions/`、`motions/` 与 `model3.json` 再重打 zip。`_raw/` 为中间件，全部 5 套打包校验完成后已清理。
- `tools/v3_work/run_outfit.ps1`（临时自动化脚本）：在 Cubism Editor 中逐套执行「打开 cmo3 → Ctrl+T 建 2048 纹理集 → 保存 → Ctrl+Alt+S 导出 SDK 4.2 moc3」的 GUI 自动化流程；完成后随临时目录一并清理。
- `tools/enumwin.py`：枚举 Windows 窗口（定位 Cubism 对话框坐标）。
- `tools/mouse.py` / `tools/key.py`：鼠标拖拽与底层按键辅助（GUI 自动化）。
- `tools/gui.ps1`：Cubism 置前 / 截图辅助。
