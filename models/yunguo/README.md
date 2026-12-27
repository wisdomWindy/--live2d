# 云果 Live2D 工程包（星布谷地 · 二创近似形象）

> 基于《星布谷地》角色「云果」（橙色狐狸少女、竖耳蓬尾、青绿围裙裙、双辫红结）做的二创近似形象 Live2D 原型工程。
> 本工程包已包含：分层规范、参数表、物理设定、表情与动作配置、本地 Web 预览原型。
> **真正的 `.moc3` 模型文件必须在 Live2D Cubism Editor 中建模后导出**；命令行环境无法直接生成；本包已把建模前的素材、结构和配置全部备齐，最后一步在 Editor 内完成即可。
>
> **2026-12-27 清理提示**：早期 v1 手写占位配置（`model/yunguo.model3.json`、`physics3.json`、`pose3.json`、`displayinfo3.json`、`model/expressions/`、`model/motions/`）与临时工作目录（`tools/v2_work/`、`tools/outfit_work/`、`assets/`）已删除；现行模型配置统一以 `model/vts/yunguo/`（基础版）与 `model/vts/yunguo_01–04/`（4 套换装）为准，下文第一至六节中的旧路径仅作历史记录，详见文末第十二节。

## 一、目录结构

```
yunguolive2d/
├── README.md                     本手册
├── model/
│   ├── yunguo.model3.json        模型描述（图层组、命中区域、31 个参数）
│   ├── yunguo.physics3.json       物理摆动（耳 / 尾 / 辫 / 前发）
│   ├── yunguo.pose3.json          姿势（部件联动组）
│   ├── yunguo.displayinfo3.json   模型元信息
│   ├── textures/
│   │   ├── yunguo_base.png        透明底基准立绘（建模底图）
│   │   ├── expr_blink.png          闭眼表情
│   │   ├── expr_smile.png          微笑表情
│   │   ├── expr_surprised.png      惊讶表情
│   │   └── expr_shy.png            害羞表情
│   ├── expressions/               5 组表情参数偏移（.exp3.json）
│   ├── motions/                    3 组动作（idle / tap_body / shake_head）
│   └── parts/                      分层部件占位（Editor 内切割后落位）
├── assets/
│   ├── reference/yunguo_base.png   带背景基准立绘（参考用）
│   └── sheets/                     分层参考图鉴（预留）
├── viewer/index.html                本地 Web 预览原型（双击即可打开）
└── docs/
    ├── 图层拆分表.md                部件绘制顺序、来源区域、绑定参数
    └── 参数表.md                    全部参数 Id / 范围 / 用途 / 物理驱动关系
```

## 二、快速预览

直接用浏览器打开 `viewer/index.html`：
- 右侧「表情」按钮切换正常 / 微笑 / 惊讶 / 害羞；
- 「动作」切换待机呼吸、点到身体、摇头；
- 滑杆对应头部转向、身体摇摆、尾巴摆动（原型为整体变换近似）。

> 预览原型用整图替换做表情与动作演示，不代表最终部件级形变；部件级形变以 Cubism Editor 建模结果为准。

## 三、Cubism Editor 建模步骤（最后一步）

### 1. 准备软件
- 安装 Live2D Cubism Editor（有免费试用版 Cubism Editor FREE）。
- 新建工程，画布比例与 `textures/yunguo_base.png` 一致（竖版 4:5）。

### 2. 导入底图并分层
1. 把 `model/textures/yunguo_base.png` 拖入画布作为基准层。
2. 对照 `docs/图层拆分表.md`，由后到前逐块切割出独立部件（后发 → 尾巴 → 腿 → 后手臂 → 躯干 → 服装 → 前手臂 → 头部 → 前发 → 耳朵 → 双辫 → 眉毛 → 眼睛 → 鼻 → 嘴 → 腮红 → 蝴蝶结）。
3. 每个部件单独成层、单独生成网格（Mesh）；眼睛内部再分眼白 / 虹膜 / 瞳孔 / 高光四层。

### 3. 建立参数并绑定
- 参数 Id 严格沿用 `docs/参数表.md` 与 `model/yunguo.model3.json`，保证播放器与配置可直接对上。
- 头部网格绑定 `ParamAngleX/Y/Z`；眼睛绑定 `ParamEyeLOpen/ROpen`、`ParamEyeBallX/Y`；嘴绑定 `ParamMouthOpenY/MouthForm`，其余按图层表对应。

### 4. 挂载物理
- 导入 `yunguo.physics3.json` 的四组物理设定（耳、尾、辫、前发），或在 Editor 物理面板内按表重建：头部 / 身体角度输入 → 耳 / 尾 / 辫 / 前发输出。

### 5. 表情与动作
- 表情：参照 `model/expressions/*.exp3.json`，把对应贴图（`textures/expr_*.png`）的五官偏移落成表情；眨眼用眼睑开合参数。
- 动作：参照 `model/motions/*.motion3.json` 做待机呼吸、轻点、摇头三段动作并循环。

### 6. 导出
- 导出为 `model/yunguo.moc3`，贴图打包进 `textures/`，与 `yunguo.model3.json` 同目录。
- 导出后即可用 pixi-live2d-display 等播放器加载 `yunguo.model3.json`。

## 四、接入播放器（建模完成后）

`viewer/index.html` 末尾已预留真实模型加载示例：

```js
import { Live2DModel } from 'pixi-live2d-display';
const model = await Live2DModel.from('../model/vts/yunguo/yunguo.model3.json');
stage.addChild(model);
```

接入后移除整图替换逻辑，改由 moc3 参数驱动部件形变；表情按钮调用 `model.setExpression(...)`，动作调用 `model.motion(...)`。

## 五、已知限制

- 当前素材为 AI 二创近似形象，非官方高清原设；商用前请自行核对版权。
- 分层独立部件尚未在 Editor 内切割，`parts/` 为占位；部件贴图需在建模时从基准立绘切出。
- 预览原型为整图近似动效，独立部件的物理摆动、眨眼、嘴部开合以最终 moc3 为准。
- 表情贴图当前保留浅暖黄背景，Editor 内做表情时以五官参数偏移为准，背景可在切割时去除。

## 六、本机已安装的免费编辑器（Live2D Cubism Editor 5.3.05 FREE）

- 安装位置：`C:\Program Files\Live2D Cubism 5.3\CubismEditor5.exe`（开始菜单搜索 "Live2D Cubism" 也可启动）。
- 安装包留存：`C:\Users\yangjianlin\Downloads\Live2D_Cubism_Setup_5.3.05.exe`（官方直链下载，数字签名 Live2D Inc. 校验通过）。
- 启动方式：打开后弹窗点「确定」以 **FREE版** 启动，无需登录、永久免费；弹窗里的「开始免费试用 PRO 42 天」可不用点（试用版产出不可商用，到期后才回落 FREE）。
- FREE 版容量上限（超出会无法保存）：贴图 1 张（≤2048px）、部件 ≤30、网格 ≤100、参数 ≤30、变形器 ≤50。
- 本工程已按 FREE 上限对齐：参数调整为 **30 个**（已去掉 `ParamEyeForm`）；`textures/yunguo_base.png` 1373×1717 可整张作为唯一贴图；23 层拆分在 30 个部件以内。
- 注意：`model/` 下现有 `.json` 是给 Web 播放器用的配置骨架，不是 Cubism Editor 的工程文件；Editor 工程为 `model/yunguo.cmo3`。
- **PSD 已导入并保存为可编辑工程**：在 Editor 中「文件 → 打开文件」选择 `model/yunguo_layers.psd`，在「模型设置」选「从PSD文件创建模型」，23 个图层已自动转为 ArtMesh 并生成默认参数（角度X/Y/Z、左眼开闭/微笑、右眼开闭/微笑、眼珠X 等）；另存为 `model/yunguo.cmo3`（约 2.1MB）。验证截图见 `docs/screenshots/cubism_imported.png`、`docs/screenshots/cubism_saved.png`。
- 后续建模建议：直接在 `yunguo.cmo3` 里继续——用「变形器」做头/发/尾的转动，把默认参数映射到 `model/yunguo.model3.json` 的参数表，再导出 `.moc3`。

## 七、配色与设定锚点（复现一致性参考）

- 毛色：橙红为主，口鼻 / 脸颊奶白，耳内粉色，尾尖深橘棕；尾巴橙白环纹。
- 服装：奶白长袖衬衫 + 青绿背带波点围裙裙（小苹果刺绣），深棕过膝袜，白棕短靴。
- 发饰：两侧短麻花辫 + 红色小蝴蝶结，头顶狐耳侧各别红结。
- 气质：腼腆认真，中性站姿，双臂自然下垂。

## 八、扩展服装与配饰设定

- 4 套换装：`01 竹露园丁`（春日农园）、`02 苹果祭`（秋收祭典）、`03 炉边暖冬`（冬日外婆家）、`04 星露夜话`（夏夜观星）+ `05 配饰图鉴`（8 件：竹叶发夹、苹果蝴蝶结、草编小斗笠、狐狸面具、藤编竹篮、星铃尾环、竹编小灯笼、苹果冰沙杯挂饰）。
- 设定图存于 `docs/outfits/`，配色、单品、Live2D 分层与换装拆分建议见 `docs/服装与装饰设定.md`。
- 所有造型均沿用原角色母版（同脸型发型、狐耳大尾、三头身、同画风），仅更换服装与装饰，可直接作为后续换装贴图与周边设计参考。

## 九、换装分层 PSD 与 Cubism 换装工程（v1 旧版归档）

> 本节记录的是 v1 旧版（白皮肤少女形象）产物，已被 v2 官方毛绒狐版整体替换；旧文件备份在 `docs/redesign/legacy_v1/`（含 `cmo3_old/`），v2 最新数据见第十节。

每套设定图已拆成自底向上的分层 PSD（层名 = 部件名），并已逐套导入 Cubism Editor 5.3.05 FREE，经「模型设置 → 从PSD文件创建模型」生成默认参数与 ArtMesh 后另存为 `.cmo3`；全部部件数 ≤ 30，符合 FREE 版上限。

| 套装 | 部件数 | 分层 PSD | Cubism 工程 | 大小 |
|---|---|---|---|---|
| 01 竹露园丁 | 27 | `model/outfits/outfit01/yunguo_01_layers.psd` | `model/outfits/outfit01/yunguo_01.cmo3` | 2,153,006 B |
| 02 苹果祭 | 26 | `model/outfits/outfit02/yunguo_02_layers.psd` | `model/outfits/outfit02/yunguo_02.cmo3` | 2,269,674 B |
| 03 炉边暖冬 | 28 | `model/outfits/outfit03/yunguo_03_layers.psd` | `model/outfits/outfit03/yunguo_03.cmo3` | 2,320,471 B |
| 04 星露夜话 | 28 | `model/outfits/outfit04/yunguo_04_layers.psd` | `model/outfits/outfit04/yunguo_04.cmo3` | 2,494,553 B |
| 05 配饰图鉴 | 8 | `model/outfits/accessories/yunguo_accessories_layers.psd` | `model/outfits/accessories/yunguo_accessories.cmo3` | 2,578,875 B |

- 每套目录下 `parts/` 为逐层导出的独立透明 PNG（与 PSD 图层一一对应）；`docs/screenshots/outfits/（临时工作目录已清理，保留导入截图）` 为拆层拼版自检图。
- 各套自底向上图层顺序（=换装叠放顺序）：
  - 01（27）：hat_straw, back_hair, tail, leg_L, leg_R, overalls, cape, arm_L, arm_R, toolbag, face_head, ear_L, ear_R, front_hair, braid_L, braid_R, ribbon_L, ribbon_R, leaf_clip, brow_L, brow_R, eye_L, eye_R, nose, mouth + 叠加层 cheek_L / cheek_R。
  - 02（26）：back_hair, tail, leg_L, leg_R, dress, haori_L, haori_R, hand_L, candy_bag, hand_R, obi, bell_cord, fox_mask, face_head, ear_L, ear_R, front_hair, braid_L, braid_R, apple_clip, brow_L, brow_R, eye_L, eye_R, nose, mouth。
  - 03（28）：back_hair, tail, leg_L, leg_R, dress_knit, basket, arm_L, arm_R, cape, scarf, face_head, ear_L, ear_R, front_hair, braid_L, braid_R, pinecone_L, pinecone_R, earpom_L, earpom_R, ribbon_L, ribbon_R, brow_L, brow_R, eye_L, eye_R, nose, mouth。
  - 04（28）：back_hair, tail, tail_ring, leg_L, leg_R, dress, sleeve_L, sleeve_R, robe_cape, obi, lantern, hand_L, hand_R, face_head, ear_L, ear_R, front_hair, braid_L, braid_R, ribbon_L, ribbon_R, moon_hairpin, brow_L, brow_R, eye_L, eye_R, nose, mouth。
  - 05（8）：leaf_hairclip, apple_bow, straw_hat, fox_mask, bamboo_basket, star_bell_tail_ring, bamboo_lantern, apple_smoothie_charm。
- 每套 PSD 已做拼回校验：按层叠回与原透明底图逐像素比对，RGB 最大差 0、Alpha 最大差 ≤1，无空层。
- 拆分脚本：`tools/split_outfits.py`（01–04，用法 `python tools/split_outfits.py all|01|02|03|04`）、`tools/split_accessories.py`（05）、`tools/prep_outfits.py`（去底）、`tools/zoom_crop.py`（局部放大定位）。
- 导入验证截图：`docs/screenshots/outfits/01/01_saved.png`、`02/02_created.png` 与 `02/02_saved.png`、`03/03_created.png` 与 `03/03_saved.png`、`04/04_created.png` 与 `04/04_saved.png`、`05/05_saved.png`。
- GUI 导入流程脚本：`tools/cubism_flow.ps1`（剪贴板粘贴 PSD 路径 → `tools/click_blue.py` 识别蓝色按钮点击）与 `tools/gui.ps1`（置前 / 截图）。
- 下一步在 Cubism 内做换装：每套 `.cmo3` 均为独立模型工程，参数命名与默认参数一致，可各自绑定变形器后导出 `.moc3`，再用同一播放器的换装切换逻辑按套加载。

## 十、形象校正与 v2 全套重构（已完成 · 官方毛绒狐版）

> 第七节「配色与设定锚点」中的「白皮肤 + 三头身少女」为早期错误设定，已作废；完整校正记录与图层清单见 `docs/形象校正_v2.md`。

- **校正依据**：《星布谷地》官方立绘与实机——云果是全身橘红绒毛、奶白脸/胸/爪、约两头身的毛绒小狐狸，白色中式立领短褂 + 青绿背带围裙裙，头顶橘色小发髻 + 绿叶，粗眉大圆眼，白色毛绒小爪，红绳小葫芦挂饰。
- **v2 立绘与换装**（1373×1717 RGBA 透明底）：
  - 基础：`docs/redesign/云果_官方风基础立绘_v2.png`（对比图 `docs/redesign/对比_旧版_官方_新版v2.png`）
  - 换装：`docs/outfits/01_竹露园丁.png`、`02_苹果祭.png`、`03_炉边暖冬.png`、`04_星露夜话.png`（均以 v2 为母版重画：毛绒狐身体 + 原服装方案）；`05_配饰图鉴.png` 不含人物，沿用原图
  - 五套总览：`docs/redesign/v2_五套总览.png`
- **贴图**：`model/textures/yunguo_base.png` 已替换为 v2 立绘；4 张表情贴图 `expr_{blink,smile,surprised,shy}.png` 由 `tools/gen_expr_v2.py` 基于 v2 分层 PSD 重新合成。
- **分层 PSD / Cubism 工程**（均已在 Cubism Editor 5.3.05 FREE 实际导入并覆盖保存）：

| 套装 | 部件数 | 分层 PSD | Cubism 工程 | cmo3 大小 |
|---|---|---|---|---|
| 基础 | 21 | `model/yunguo_layers.psd` | `model/yunguo.cmo3` | 2,828,493 B |
| 01 竹露园丁 | 24 | `model/outfits/outfit01/yunguo_01_layers.psd` | `model/outfits/outfit01/yunguo_01.cmo3` | 3,031,790 B |
| 02 苹果祭 | 26 | `model/outfits/outfit02/yunguo_02_layers.psd` | `model/outfits/outfit02/yunguo_02.cmo3` | 3,246,595 B |
| 03 炉边暖冬 | 27 | `model/outfits/outfit03/yunguo_03_layers.psd` | `model/outfits/outfit03/yunguo_03.cmo3` | 3,315,308 B |
| 04 星露夜话 | 27 | `model/outfits/outfit04/yunguo_04_layers.psd` | `model/outfits/outfit04/yunguo_04.cmo3` | 3,330,343 B |
| 05 配饰图鉴 | 8 | `model/outfits/accessories/yunguo_accessories_layers.psd` | `model/outfits/accessories/yunguo_accessories.cmo3` | 2,578,875 B（沿用） |

- **图层顺序（由后到前）**：
  - base（21）：tail, leg_L, leg_R, overalls, arm_L, arm_R, gourd, hair_bun, ear_L, ear_R, face_head, braid_L, braid_R, brow_L, brow_R, eye_L, eye_R, nose, mouth, cheek_L, cheek_R
  - 01（24）：tail, hat_straw, leg_L, leg_R, overalls, arm_L, arm_R, cape, toolbag, hair_bun, leaf_clip, ear_L, ear_R, face_head, braid_L, braid_R, brow_L, brow_R, eye_L, eye_R, nose, mouth, cheek_L, cheek_R
  - 02（26）：tail, leg_L, leg_R, dress, haori, obi, bell_cord, fox_mask, arm_L, arm_R, candy_bag, hair_bun, apple_clip, ear_L, ear_R, face_head, braid_L, braid_R, brow_L, brow_R, eye_L, eye_R, nose, mouth, cheek_L, cheek_R
  - 03（27）：tail, leg_L, leg_R, dress_knit, cape, scarf, arm_L, arm_R, basket, hair_bun, pinecone_L, pinecone_R, earpom_L, earpom_R, ear_L, ear_R, face_head, braid_L, braid_R, brow_L, brow_R, eye_L, eye_R, nose, mouth, cheek_L, cheek_R
  - 04（27）：tail, tail_ring, leg_L, leg_R, dress, robe_cape, sleeve_L, sleeve_R, obi, lantern, arm_L, arm_R, hair_bun, ear_L, ear_R, moon_hairpin, face_head, braid_L, braid_R, brow_L, brow_R, eye_L, eye_R, nose, mouth, cheek_L, cheek_R
- **校验**：5 套 PSD 按层叠回与原透明底图逐像素比对，RGB 最大差 1、Alpha 最大差 1，无空层；部件数 21–27 均在 FREE 版上限 30 以内；5 个 cmo3 大小互不相同且与截图标题栏工程名一致（`docs/screenshots/v2/*_saved.png`）。
- **脚本**：`tools/split_v2.py [base|01|02|03|04|all]`（v2 拆分；脸底五官洞用 OpenCV TELEA 修补，04 用独立坐标组）、`tools/clean_alpha.py`（03/04 抠图白边清理）、`tools/gen_expr_v2.py`（表情贴图）、`tools/v2_contact.py`（五套总览）、`tools/cubism_flow.ps1`（Cubism 自动导入保存，已补覆盖确认）。
- **旧版归档**：`docs/redesign/legacy_v1/`（旧 01–04 换装图、`yunguo_base_anime.png`、`yunguo_base_v1.png`、`expr_*_v1.png`、`cmo3_old/`）。
- **尚未做**：cmo3 目前只完成「PSD→ArtMesh + 默认参数」导入骨架，尚未在 Editor 内做网格细分、参数绑定、物理与 `.moc3` 导出；03/04 抠图外轮廓尚有少量笔触噪点可再修。

## 十一、VTube Studio 模型包（全套 5 套 · 2026-12-27）

- **已完成**：`model/yunguo.cmo3` 与 `model/outfits/outfit01–04/yunguo_0X.cmo3` 均已在 Cubism 5.3.05 FREE 中创建 2048 纹理集并保存；全部通过「导出运行时文件 → 导出为 moc3 文件」以 SDK 4.2 / SDK 输出类型真实导出（MOC3 头均为 `MOC3 v4`，每套 2048×2048 单图集 + cdi3 27 参数）。
- **VTS 模型包（5 套造型，各自独立可载入）**：

| 模型目录 | 造型 | 部件数 | moc3 大小 | 入口文件 |
|---|---|---|---|---|
| `model/vts/yunguo/` | 基础版 | 21 | 20,352 B | `yunguo.model3.json` |
| `model/vts/yunguo_01/` | 01 竹露园丁 | 24 | 14,848 B | `yunguo_01.model3.json` |
| `model/vts/yunguo_02/` | 02 苹果祭 | 26 | 15,424 B | `yunguo_02.model3.json` |
| `model/vts/yunguo_03/` | 03 炉边暖冬 | 27 | 15,680 B | `yunguo_03.model3.json` |
| `model/vts/yunguo_04/` | 04 星露夜话 | 27 | 15,680 B | `yunguo_04.model3.json` |

  每个目录自包含：`<name>.moc3`、`<name>.2048/texture_00.png`、`<name>.cdi3.json`、`<name>.model3.json`、5 个 `expressions/expr_*.exp3.json`、3 个 `motions/*.motion3.json`。
- **挂件素材**：`model/vts/items/` 17 张透明 PNG（gourd/straw hat/leaf clip/cape/toolbag/fox mask/apple clip/candy bag/bell cord/scarf/pinecone L·R/earpom L·R/moon hairpin/lantern/tail_ring）。
- **压缩包**：`model/VTS模型包_全套.zip`（含 `yunguo/`、`yunguo_01/`–`yunguo_04/`、`items/`、`README_VTS.md`）；旧 `VTS模型包_基础版.zip` 已被取代并清理。使用步骤与限制见 `docs/VTS_使用说明.md`。
- **如实记录的限制**：Cubism FREE 下导出链路打通，但参数→变形器的关键帧绑定未成功写入（每套 27 参数已声明，但拖动参数/摄像头驱动/动作与表情暂无实际变形）；physics3.json 未生成（VTS 包内未引用）；VTS 一个模型只认一个 moc3，换装需在模型列表切换 `yunguo_01`–`yunguo_04`（或用热键绑定加载指定模型），不能在单模型内实时换装。本机未安装 VTS，未做 VTS 实机载入验证。

## 十二、冗余文件清理（2026-12-27）

- **已删除的临时工作目录**（约 261 MB）：
  - `tools/v2_work/`（v2 拆层网格图、拼版与 266 张 Cubism 调试截图）；其中被文档引用的 10 张关键证据已迁移到 `docs/screenshots/v2/`（`base/01–04_sheet.png`、`base/01–04_saved.png`）。
  - `tools/outfit_work/`（v1 换装去底/网格/拼版草稿；验证截图保留在 `docs/screenshots/outfits/`）。
  - `tools/crop_*.png`、`tools/grid_preview.png`、`tools/layers_sheet.png`（v1 局部裁剪草稿）。
  - `assets/`（旧 v1 带背景参考图与空目录；v2 参考图在 `docs/redesign/`）。
- **已删除的过期占位配置**（v1 手写骨架，引用不存在的 `yunguo.moc3` / 30 个参数 / 四组未绑定物理，已被 VTS 包取代）：`model/yunguo.model3.json`、`model/yunguo.physics3.json`、`model/yunguo.pose3.json`、`model/yunguo.displayinfo3.json`、`model/expressions/`、`model/motions/`。
- **已删除的重复导出**：`model/vts/base/`（Cubism 原始导出中间件，与 `model/vts/yunguo/` 内的 moc3/cdi3/贴图完全一致）；`model/vts/yunguo/README_VTS.md`（与 `docs/VTS_使用说明.md` 重复，压缩包内仍保留一份）。
- **保留的正式产物**：`model/yunguo.cmo3`、`model/yunguo_layers.psd`、`model/parts/`、`model/outfits/`（各套 PSD/cmo3/parts）、`model/textures/`、`model/vts/{yunguo,yunguo_01,yunguo_02,yunguo_03,yunguo_04,items}/`、`model/VTS模型包_全套.zip`、`docs/`、`viewer/`、`tools/` 脚本与 `docs/redesign/legacy_v1/` 旧版归档。
- **第二轮清理（补齐 01–04 VTS 包后）**：导出中间件 `model/vts/_raw/`（4 套 Cubism 原始导出副本）、Cubism 操作截图与临时自动化脚本 `tools/v3_work/`、已被全套包取代的 `model/VTS模型包_基础版.zip` 均已删除；`docs/VTS_使用说明.md` 同步更新为全套 5 套口径。
- 同步修正了 `README.md`、`docs/{图层拆分表,形象校正_v2,服装与装饰设定}.md` 与 `viewer/index.html` 中的旧路径引用。

## 十三、说明视频（云果音色配音 · 2026-12-27）

- **成片**：`video/云果Live2D模型说明_云果配音.mp4`（1920×1080 / 30fps / H.264 / AAC 44.1kHz 单声道，4 分 37 秒，12.8 MB）；外挂字幕 `video/云果Live2D模型说明_云果配音.srt`（30 条）。
- **内容（8 段）**：开场 → 五套造型与分层 → Cubism 工程与 moc3 导出 → VTube Studio 打开方法 → 换装与换装饰（17 个挂件）→ 表情与动作 → 当前限制（如实说明）→ 下一步与结尾。
- **配音**：无公开官方中文语音素材，先用在线文生音频按云果角色设定生成参考音色（软糯清甜、略腼腆、轻微川味，F0≈329Hz），再用本地 `Fun-CosyVoice3-0.5B-2512` 零样本克隆统一整片旁白；属云果风格音色，非官方配音原声。
- **QC**：音轨峰值 0.956、削波 0%、静音比 26.3%；已抽帧核对字幕与版式。
- **工程与复跑**：`video/README.md`、`video/storyboard.py`、`render_slides.py`、`gen_voice.py`、`assemble_video.py`。
- **口径更新（2026-12-27 后续）**：成片录制时 01–04 尚未导出 moc3，片中“01–04 待导出”为当时状态；本轮已补齐 01–04 的纹理集、moc3 与 VTS 模型包（见第十一节），成片与字幕未重录。
