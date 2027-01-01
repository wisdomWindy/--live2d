# 云果 VTube Studio 模型包使用说明（v12 标准 · 五套全量包）

更新时间：2026-12-28。**本文取代此前“27/27、2048 图集、无 physics3”的旧说明。**

> **2026-12-29 · v13 更新（现行交付）**：五套全量包已按 v13 商业流程重建——**45 个参数**（38 个 v13 基准 + 旧包 7 个）、**9 组物理**（后发 / 侧发 L/R / 辫 L/R / 呆毛 / 尾根 / 尾梢 / 葫芦流苏，共 29 顶点）、17 Warp / 5–6 Rotation、moc3 大小 745,856–766,336 B；动作曲线不再写入物理输出参数。`yunguo_natural` 为 **38 参数** v13 基准，在 `model/VTS模型包_云果_v13.zip` 单独交付；五套包为 `model/VTS模型包_全套.zip`。下文表格里的参数数/moc 大小/物理组数均为 v12 记录，仅作历史对照，v13 实测以 [`V13_商业流程完善说明.md`](V13_商业流程完善说明.md) 与 [`diagnostics/v5_natural/v13_qa_report.md`](diagnostics/v5_natural/v13_qa_report.md) 为准。

> 全量包五套：基础版 `yunguo`、`yunguo_01` 竹露园丁、`yunguo_02` 苹果祭、`yunguo_03` 炉边暖冬、`yunguo_04` 星露夜话。五套都已按 v12 标准重建。
>
> 另有 `yunguo_natural` 作为 26 参数的 v12 基准模型单独保留（在 `VTS模型包_云果_v12.zip` 中），不在全量包内。完整同步细节见 [`服装模型标准同步说明.md`](服装模型标准同步说明.md)。

## 1. 这一版交付了什么

五套模型均为 **MOC3 v5 / 单张 4096×4096 图集 / 8 个 Part / 3 组物理 / 33 个参数全部绑定 / 13 个表情 / 11 个动作**。

| 模型目录 | 造型 | ArtMesh | 顶点 / 三角形 | moc3 大小 | 入口文件 |
|---|---|---:|---:|---:|---|
| `model/vts/yunguo/` | 基础版（含小葫芦） | 34 | 7110 / 12080 | 719,232 B | `yunguo.model3.json` |
| `model/vts/yunguo_01/` | 01 竹露园丁 | 33 | 6922 / 11832 | 716,800 B | `yunguo_01.model3.json` |
| `model/vts/yunguo_02/` | 02 苹果祭 | 33 | 7811 / 13328 | 736,512 B | `yunguo_02.model3.json` |
| `model/vts/yunguo_03/` | 03 炉边暖冬 | 33 | 7628 / 13134 | 737,280 B | `yunguo_03.model3.json` |
| `model/vts/yunguo_04/` | 04 星露夜话 | 33 | 7906 / 13558 | 725,696 B | `yunguo_04.model3.json` |

每个模型目录都是自包含的 VTS 运行时包（以 `yunguo` 为例）：

- `yunguo.moc3`：MOC3 v5 模型本体。
- `yunguo.4096/texture_00.png`：4096×4096 RGBA 单图集。
- `yunguo.cdi3.json`、`yunguo.physics3.json`：运行时参数显示信息与 3 组物理（Tail / Braid / TopKnot）。
- `yunguo.model3.json`：VTS 入口，挂接 13 个表情、11 个动作，引用本目录全部资源。
- `expressions/`：`expr_normal / expr_blink / expr_smile / expr_surprised / expr_shy / expr_angry / expr_sad / expr_wink / expr_sleepy / expr_think / expr_excited / expr_pout / expr_curious`。
- `motions/`：`Idle / TapBody / ShakeHead / Wave / Nod / AngryShake / Dance / Yawn / LookAround / Excited / Greet`，全部曲线 30 Hz。
- `animations/idle.motion3.json`：VTS Idle 自动播放动画。
- `yunguo.vtube.json`：VTS 预设，含参数映射与物理设置，可直接被 VTS 识别。

**结构与动作**：

- 双臂各为整条手臂单网格 + 肩/肘/腕三层嵌套权重 Warp；`ParamArmL/R`、`ParamArmLElbow/RElbow`、`ParamArmLWrist/RWrist` 共 6 个参数实际驱动。
- `Greet` 为双手挥手：画面左臂抬到肩/脸侧、画面右臂抬到胸前，两个手腕错开半拍摆动；`Wave` 也注入同样手臂曲线并保留原有脸/身体曲线。
- 转头采用五官视差：头骨/耳/发外轮廓 0.14×，眼睛/眼睑/嘴/眉/脸颊 0.62×，鼻子 0.72×，前发 0.40×；避免整张脸横移。
- 33 个参数 = v12 基准 26 个 + 旧换装 7 个（`ParamBrowLX/RX`、`ParamBrowLAngle/RAngle`、`ParamBrowLForm/RForm`、`ParamCheek`），全部绑定。
- 四套换装的手臂最大角度因服装收窄（详见标准同步说明第 3 节）；`yunguo_03` 的张口层借用 v12 标准层，`yunguo_04` 使用独立头脸与眼/嘴坐标。

## 2. 在 VTube Studio 里使用

1. **解压**：把 `VTS模型包_全套.zip` 解压到临时目录，得到 `yunguo/`、`yunguo_01/`–`yunguo_04/`、`items/` 与 `README_VTS.md`。
2. **安装模型**：把五个模型文件夹**整文件夹**复制到 VTS 的模型目录，保持 `*.4096/`、`expressions/`、`motions/`、`animations/` 和入口 json 的相对位置：
   - Steam 库 → 右键 VTube Studio → 管理 → 浏览本地文件 → `VTube Studio_Data\StreamingAssets\Live2DModels\`；
   - 或 VTS 使用的 `文档\VTube Studio\Live2DModels\`。
3. **刷新并载入**：VTS 左侧「模型 / Models」面板刷新，列表出现 `yunguo`、`yunguo_01`–`yunguo_04`；点击缩略图切换。文件夹内若没有缩略图，VTS 会使用默认图标或从模型生成。
4. **换装**：VTS 一个模型只读一个 `.moc3`；换装就是切换五个模型。可在 VTS 快捷键里给“加载指定模型”分别绑键。
5. **挂件**：`items/` 共 17 张透明 PNG（葫芦、草帽、叶子发夹、小披肩、工具包、狐狸面具、苹果发夹、糖果袋、铃铛绳、围巾、松果左/右、耳罩毛球左/右、月亮发簪、灯笼、尾巴光环）。在 VTS「Items」加载为自定义 Item，再手动对齐/绑定；它们是独立静态图，不是模型内部可换装贴图。
6. **表情与动作**：在 VTS 的 Expressions / Animations 面板选择 13 个表情或 11 个动作，也可绑定热键。`Greet` 与 `Wave` 都含手臂挥手；`Idle` 含手臂小幅呼吸摆动。
7. **摄像头追踪**：开启 face tracking 后，FaceAngle、眼开合、嘴等由 VTS 写入 ParamAngle / ParamEye / ParamMouth；模型参数范围与 VTS 预设已经配套。

## 3. 实测

VTube Studio 1.35.10 逐套自动加载最终运行时：

| 模型 | 参数 / ArtMesh | moc consistency | 平均物理 FPS（5/5） |
|---|---|---|---:|
| `yunguo` | 33 / 34 | 通过 | 60.007 |
| `yunguo_01` | 33 / 33 | 通过 | 59.975 |
| `yunguo_02` | 33 / 33 | 通过 | 60.000 |
| `yunguo_03` | 33 / 33 | 通过 | 60.008 |
| `yunguo_04` | 33 / 33 | 通过 | 60.000 |

五套实机实拍见 `docs/screenshots/v12_five_models_vts_greet.png`；每套的转头矩阵、手臂极值图和构建摘要见 `docs/diagnostics/outfits/<key>/`。

## 4. 当前限制

- **换装不是模型内实时滑杆**：切换造型仍要切换模型；单套衣服与挂件不能在一个 `.moc3` 里任意替换。
- **服装手臂幅度克制**：换装肩部上限 15°–32°（基础版为 55°），以适配长袖、斗篷、尾巴与原稿手臂挖空。抬手偏高时 outfit01 帽子/尾巴附近仍可能有轻微补洞涂抹。
- **基础版参数为 33 个**：保留了旧包 13 个表情用到的 7 个控制；`yunguo_natural` 是 26 参数版本，不要混用其预设或动作命名。
- **outfit03 张口兼容**：冬装原稿为闭嘴画稿，张嘴表情的张口层来自 v12 基准；闭合状态保留冬装原画。
- **挂件与布料**：`items/` 是静态 PNG；画进服装层的披肩/工具包/果糖袋/提篮/提灯随对应身体或手臂刚体变形，不是逐件布料物理。
- **物理为 3 组**：Tail / Braid / TopKnot，不是全身服装布料模拟。

## 5. 复现

- 运行时生成：`tools/v5_work/prepare_outfit_layers.py` → `build_outfit_natural.py base outfit01 outfit02 outfit03 outfit04` → `outfit_assets.py` → `package_standard.py`。
- 校验：`tools/verify_moc3_bindings.py model\vts\yunguo_0X\yunguo_0X.moc3`。
- 详细步骤、每套关节范围和源文件位置见 [`服装模型标准同步说明.md`](服装模型标准同步说明.md)。

## 6. 历史说明

- 本文之前的 2026-12-28 版本曾记录 27/27 参数、MOC3 v4、2048 图集、无物理；那是 v12 之前的旧结构，现已被本页的五套 v12 标准运行时取代，压缩包也已刷新。
- v6/v7/v8 的单模型升级记录保留在 `docs/V6_自然绑定说明.md`、`V7_自然绑定说明.md`、`V8_全参数绑定说明.md`；v12 基准与五套全量包的关系见 `docs/V12_完整结构交付说明.md` 与 `docs/服装模型标准同步说明.md`。
