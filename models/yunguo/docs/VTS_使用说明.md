# 云果 VTube Studio 模型包说明（全套 5 套造型）

更新时间：2026-12-27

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
- **Cubism 工程**：`model/yunguo.cmo3` 与 `model/outfits/outfit01–04/yunguo_0X.cmo3` 均已在 FREE 版内新建 2048 纹理集、保存并导出：基础版 5,802,505 B，01 6,220,305 B，02 6,618,666 B，03 6,792,050 B，04 6,815,397 B。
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
6. **表情**：VTS 设置 → 快捷键 → Expressions，给 `expr_normal / expr_blink / expr_smile / expr_surprised / expr_shy` 各绑一个键。
7. **动作**：VTS 设置 → 快捷键 → Animations，给 `Idle / TapBody / ShakeHead` 绑键播放。
8. **摄像头追踪**：在 VTS 摄像头设置里开启 face tracking，角度/眼/嘴参数会由 VTS 自动写入。

## 3. 当前限制（如实说明）

- **参数绑定尚未完成（5 套一致）**：Cubism FREE 下已完成导出链路（纹理集 → moc3 → model3.json → 图集），每个模型里有 27 个参数声明与自动生成的变形器结构，但 ArtMesh / 变形器到参数的关键帧绑定没有成功写入。因此：
  - VTS 可以加载并显示模型（5 套造型外观完整）；
  - 表情、动作文件格式正确、可被调用，但在绑定补齐前，**拖动参数/摄像头追踪/播放动作暂时不会带来明显外观变化**；
  - `physics3.json` 未由 Cubism 生成（手写占位文件未放入 VTS 包，避免 VTS 解析报错）。
- **换装方式**：VTS 不支持在同一个模型内实时替换 moc3，切换 01–04 造型需从模型列表加载对应模型（不是模型内服装滑杆）。
- **挂件是独立 PNG**：`items/` 为静态透明图，位置/缩放需在 VTS Item 面板手动对齐；不是已经绑定到模型部件上的换装贴图。
- 下一轮需要：在 Cubism 中完成「参数→变形器关键帧」绑定（角度 X/Y/Z、眼开合、嘴开合、呼吸、右臂/尾巴/耳朵摆动）→ 生成物理 → 重新导出 5 套 moc3 → 重新运行 `tools/build_vts_package.py` 即可在 VTS 内实现完整的换装外观 + 挂件 + 表情动作驱动。

## 4. 复现脚本

- `tools/build_vts_package.py`：把 Cubism 导出的 `model/vts/_raw/outfit01–04/`（`*.moc3`、`*.2048/texture_00.png`、`*.cdi3.json`）组装成 `model/vts/yunguo_01–04/`（含 `model3.json`、表情、动作），校验基础版 `model/vts/yunguo/`，重建 `model/vts/items/` 并打包 `model/VTS模型包_全套.zip`。`_raw/` 为中间件，打包完成后已清理；需要重新组装时先按同样导出设置再从 Cubism 导出到 `_raw/outfit0X/`。
- `tools/v3_work/run_outfit.ps1`（临时自动化脚本）：在 Cubism Editor 中逐套执行「打开 cmo3 → Ctrl+T 建 2048 纹理集 → 保存 → Ctrl+Alt+S 导出 SDK 4.2 moc3」的 GUI 自动化流程；完成后随临时目录一并清理。
- `tools/enumwin.py`：枚举 Windows 窗口（定位 Cubism 对话框坐标）。
- `tools/mouse.py` / `tools/key.py`：鼠标拖拽与底层按键辅助（GUI 自动化）。
- `tools/gui.ps1`：Cubism 置前 / 截图辅助。