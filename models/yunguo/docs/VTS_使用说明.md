# 云果 VTube Studio 模型包说明（基础版）

更新时间：2026-12-27

## 1. 这一版交付了什么

- **真实可载入的 Live2D 模型（基础版 / 官方毛绒狐 v2 立绘）**
  - `model/vts/yunguo/yunguo.moc3`：由 Live2D Cubism Editor 5.3.05 FREE 实际导出（`导出运行时文件 → 导出为moc3文件`，输出版本「适用于SDK 4.2 / Cubism 4.2」，输出类型 SDK，MOC3 头为 `MOC3 v4`）。
  - `model/vts/yunguo/yunguo.2048/texture_00.png`：Cubism 自动排布的 2048×2048 图集贴图（FREE 版限 1 张 ≤2048，21 个部件全部排入）。
  - `model/vts/yunguo/yunguo.cdi3.json`：Cubism 导出的参数/显示信息（27 个参数：角度 X/Y/Z、左/右眼开合、左/右眼微笑、眼珠 X/Y、眉、嘴、脸颊、身体旋转 X/Y/Z、呼吸、头发摆动等）。
  - `model/vts/yunguo/yunguo.model3.json`：VTS 读取的入口文件，引用上面的 moc3、图集、cdi3，并挂接 5 个表情（`expressions/expr_*.exp3.json`）与 3 个动作（`motions/*.motion3.json`，带标准 `Meta` 块）。
  - `model/yunguo.cmo3`：Cubism 工程，已创建 2048 纹理集并保存（2,828,493 B → 5,802,505 B，内嵌纹理集）。
- **VTS 挂件（Item）素材**：`model/vts/items/` 共 17 张透明底 PNG，来自 v2 各套拆分部件的独立配饰：葫芦挂件、草帽、叶子发夹、小披肩、工具包、狐狸面具、苹果发夹、糖果袋、铃铛绳、围巾、松果左/右、耳罩毛球左/右、月亮发簪、灯笼、尾巴光环。可在 VTS 里作为独立 Item 加载、绑定跟随模型、用热键显隐。
- **一键压缩包**：`model/VTS模型包_基础版.zip`（内含 `yunguo/` 模型文件夹、`items/` 挂件图与本说明）。

## 2. 在 VTube Studio 里使用

> 本机未安装 VTube Studio，以下路径按 VTS 常规目录给出；功能尚未经 VTS 实机载入验证（moc3 已由 Cubism 正常导出）。

1. **安装 VTS**：Steam 搜索 VTube Studio（基础版免费）安装并启动一次，让它生成模型目录。
2. **放入模型**：把 `model/vts/yunguo` 整个文件夹复制到 VTS 的模型目录，通常是：
   - Steam 库 → 右键 VTube Studio → 管理 → 浏览本地文件 → `VTube Studio_Data\StreamingAssets\Models\`
   - 或 `文档\VTube Studio\Models\`
3. **载入**：VTS 左侧「模型（Models）」面板 → 刷新/扫描 → 选中 `yunguo`（入口 `yunguo.model3.json`）加载。应显示 v2 毛绒狐版云果（橘红绒毛、背带围裙、尾巴）。
4. **换装（01–04）**：VTS 一个模型只认一个 `.moc3`，换装的做法是「每套服装一个独立模型」，在 VTS 模型列表点不同缩略图切换。目前只导出了**基础版**的 moc3；`outfit01–04` 的 `.cmo3` 还在 `model/outfits/outfit0X/`，需下一轮按同样步骤（新建 2048 纹理集 → 导出 moc3 → 组装 model3.json）后才能作为可切换换装模型载入。
5. **换装饰（Items）**：VTS 左侧「Items」→ 加载自定义 Item（透明 PNG），选 `items/` 里的配饰图；在 Item 设置里可绑定到模型跟随/调整位置，并设为 Item Scene 后用热键一键显隐。
6. **表情**：VTS 设置 → 快捷键 → Expressions，给 `expr_normal / expr_blink / expr_smile / expr_surprised / expr_shy` 各绑一个键。
7. **动作**：VTS 设置 → 快捷键 → Animations，给 `Idle / TapBody / ShakeHead` 绑键播放。
8. **摄像头追踪**：在 VTS 摄像头设置里开启 face tracking，角度/眼/嘴参数会由 VTS 自动写入。

## 3. 当前限制（如实说明）

- **参数绑定尚未完成**：Cubism FREE 下已完成导出链路（纹理集 → moc3 → model3.json → 图集），模型里有 27 个参数声明与 12 个自动生成的变形器结构，但 ArtMesh / 变形器到参数的关键帧绑定没有成功写入。因此：
  - VTS 可以加载并显示模型；
  - 表情、动作文件格式正确、可被调用，但在绑定补齐前，**拖动参数/摄像头追踪/播放动作暂时不会带来明显外观变化**；
  - `physics3.json` 未由 Cubism 生成（手写占位文件未放入 VTS 包，避免 VTS 解析报错）。
- **01–04 换装**：目前只有 PSD 与 cmo3，尚未导出各自的 moc3 模型包。
- 下一轮需要：在 Cubism 中完成「参数→变形器关键帧」绑定（角度 X/Y/Z、眼开合、嘴开合、呼吸、右臂/尾巴/耳朵摆动）→ 生成物理 → 重新导出 5 套 moc3 → 各自套用本目录的 model3.json/表情/动作模板，即可在 VTS 内实现完整换装 + 挂件 + 表情动作。

## 4. 复现脚本

- `tools/build_vts_package.py`：按 Cubism 导出的 moc3/图集/cdi3 重新生成 VTS 包（model3.json、表情、动作、items）。再次从 Cubism 导出时先把文件落到 `model/vts/base/` 再运行本脚本；当前 `base/` 中间件已清理。
- `tools/enumwin.py`：枚举 Windows 窗口（定位 Cubism 对话框坐标）。
- `tools/mouse.py` / `tools/key.py`：鼠标拖拽与底层按键辅助（GUI 自动化）。
- `tools/gui.ps1`：Cubism 置前 / 截图辅助。