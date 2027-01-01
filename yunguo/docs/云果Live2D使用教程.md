# 云果 Live2D 使用教程（VTube Studio 全流程）

配套讲解视频：[`video/云果Live2D使用教程_云果配音.mp4`](../video/云果Live2D使用教程_云果配音.mp4)（1920×1080 / 30fps，云果风格音色配音，内嵌字幕；同目录附 `.srt` 外挂字幕）。

> 音色说明：片中旁白使用项目内的云果风格参考音色（`video/reference/yunguo_ref.wav`）经本地 CosyVoice3 零样本克隆合成，是按角色设定生成的云果风格音色，**不是官方配音演员原声**。

---

## 1. 模型包里有什么

交付目录：`model/vts/`

| 目录 | 内容 | 入口文件 |
|---|---|---|
| `yunguo/` | 基础版云果（v31 最新绑定：38 参数 / 35 绘制部件，重做闭眼、眉层清理与眼球跟随） | `yunguo.model3.json` |
| `yunguo_01/` | 换装 01 竹露园丁 | `yunguo_01.model3.json` |
| `yunguo_02/` | 换装 02 苹果祭 | `yunguo_02.model3.json` |
| `yunguo_03/` | 换装 03 炉边暖冬 | `yunguo_03.model3.json` |
| `yunguo_04/` | 换装 04 星露夜话 | `yunguo_04.model3.json` |
| `items/` | 17 张透明 PNG 挂件：草帽、狐狸面具、围巾、灯笼、月亮发簪、尾巴光环、葫芦挂件等 | 在 VTS 中作为自定义 Item 加载 |

每个模型文件夹都是自包含的 VTS 运行时包，**必须整体保留、不能只拷贝单个 moc3**：

```
yunguo/
├─ yunguo.moc3                    模型本体（MOC3 v5）
├─ yunguo.4096/texture_00.png     4096×4096 图集
├─ yunguo.model3.json             VTS 入口
├─ yunguo.cdi3.json               参数显示信息
├─ yunguo.physics3.json           物理配置
├─ yunguo.vtube.json              VTS 预设（含追踪映射与待机动画）
├─ expressions/                   13 个表情 .exp3.json
├─ motions/                       11 段动作 .motion3.json
└─ animations/idle.motion3.json   自动待机动画
```

当前基础版自带 **13 个表情**：`normal / blink / smile / surprised / shy / angry / sad / wink / sleepy / think / excited / pout / curious`；**11 段动作**：`Idle / TapBody / ShakeHead / Wave / Nod / AngryShake / Dance / Yawn / LookAround / Excited / Greet`。

---

## 2. 六步快速开始

1. **安装 VTube Studio**：Steam 搜索安装，免费基础版即可。
2. **放入模型**：把 `yunguo`、`yunguo_01`、`yunguo_02`、`yunguo_03`、`yunguo_04` 五个文件夹**整文件夹**复制进 VTS 的 `Live2DModels` 目录：
   - Steam 版常见路径：`…\steamapps\common\VTube Studio\VTube Studio_Data\StreamingAssets\Live2DModels\`
   - 文档版常见路径：`…\Documents\VTube Studio\Live2DModels\`
3. **载入模型**：启动 / 重启 VTS → 左侧「模型 / Models」面板刷新 → 选择 `yunguo` → 打开 `yunguo.model3.json`。
4. **校准追踪**：打开摄像头 / Face Tracking，允许权限；脸正对镜头、自然睁眼闭嘴，做一次中性表情校准。
5. **绑定热键与挂件**：在 VTS「设置 → 热键」里为常用表情、动作、五套模型加载绑键；在「物品 / Items」面板加载 `items/*.png` 并绑定跟随模型。
6. **接入直播 / 录屏**：VTS 打开虚拟摄像头或 Spout2 输出 → OBS 添加对应采集源 → 打开麦克风口型同步 → 试播 30 秒后开播。

---

## 3. 认清每个模型文件夹

- `*.model3.json`：**唯一的载入入口**，VTS 模型面板选它；不要选 `moc3` 或 `cdi3`。
- `*.moc3`：模型本体；`*.4096/texture_00.png`：贴图，路径必须和 `model3.json` 里的相对路径一致。
- `*.physics3.json`：物理配置，耳朵、尾巴、辫子等摆动由此驱动。
- `expressions/`：13 个表情；`motions/`：11 段动作；`animations/idle.motion3.json`：VTS 自动待机动画。
- `*.vtube.json`：VTS 预设，包含参数映射、待机动画字段与热键默认配置；不要删除或改名。
- 换装是**切换独立模型**：五套服装各自是一个完整模型，不是同一个模型里的换装滑杆。

---

## 4. 在 VTube Studio 中的详细使用流程

### 4.1 安装与载入

1. Steam 安装并启动 VTube Studio；首次启动按提示完成基础设置与摄像头选择。
2. 将五个模型文件夹整个复制到 `Live2DModels` 目录；确认目录下直接是 `yunguo/…`，没有多套一层 `yunguo/yunguo/`。
3. 回到 VTS，打开左侧「模型 / Models」面板，点击刷新；列表中出现基础版与四套换装缩略图。
4. 点击基础版云果（`yunguo.model3.json`）加载。若列表里没有，重启 VTS 或检查文件夹层级。

### 4.2 打开面部追踪与校准

1. 在模型面板或设置中开启摄像头 / Face Tracking（Face Rig），首次会请求摄像头权限，选择允许。
2. 保持脸正对镜头、自然睁眼、嘴巴闭合，执行一次中性表情校准（Calibrate）。
3. 检查以下驱动是否正常：
   - 转头 → `ParamAngleX / Y / Z`（五官视差，不是整张脸横移）；
   - 眨眼 → `ParamEyeLOpen / ParamEyeROpen`（v31 标准上睫毛下移 + 眼眶剪裁，闭眼线落在下眼睑）；
   - 眼珠跟随 → `ParamEyeBallX / Y`（水平约 ±13px、垂直约 ±8.5px，被眼眶剪裁遮罩约束）；
   - 嘴巴开合与嘴型 → `ParamMouthOpenY / ParamMouthForm`；
   - 眉毛 → `ParamBrowLY / RY / Form / Angle`；
   - 物理 → 尾巴、辫子、呆毛等随头部动作轻摆。
4. 麦克风口型同步（LipSync）：做口播或唱歌直播时，在 VTS 中开启麦克风输入并选择设备，嘴型会跟随人声开合。

> 提示：`think`、`sleepy` 等表情文件自带固定视线（`ParamEyeBallX / Y` 参数值），选中时眼珠按表情方向固定；想恢复摄像头跟随，切回 `normal` 或关闭表情即可。

### 4.3 表情、动作与热键

在 VTS「设置 → 热键（Hotkeys）」中可绑定的常用项（建议映射，可按自己习惯改）：

| 建议键 | 类型 | 目标 | 说明 |
|---|---|---|---|
| `F1` | 加载模型 | `yunguo.model3.json` | 切回基础版 |
| `F2`–`F5` | 加载模型 | `yunguo_01`–`yunguo_04` | 一键换装 |
| `G` | 播放动画 | `Greet` | 双手挥手打招呼 |
| `W` | 播放动画 | `Wave` | 抬手挥手 |
| `N` | 播放动画 | `Nod` | 点头 |
| `L` | 播放动画 | `LookAround` | 左右张望 |
| `Space` | 切换表情 | `smile` / `blink` / `normal` | 微笑 / 眨眼 / 恢复 |
| `E` | 切换表情 | `excited` | 兴奋 |
| `Q` | 切换表情 | `surprised` | 惊讶 |
| `H` | 切换表情 | `shy` | 害羞 |

说明：
- `Idle` 是自动待机动画；在 `yunguo.vtube.json` 中已配置 `IdleAnimation: idle.motion3.json`。
- `Greet` 与 `Wave` 会抬起手臂挥手，适合打招呼。
- 表情（P4）与一次性动作（P3）的优先级高于面部追踪（P2）；播放结束或切回 `normal` 后自动回到摄像头追踪状态。
- 13 个表情与 11 段动作在 `expressions/`、`motions/` 下，文件名即 VTS 中显示的名称。

### 4.4 换装与挂件

- **换装**：在模型面板点选四套换装之一即可；直播时建议绑 F1–F5 加载热键。换装是加载另一个独立模型，会重新载入模型，不是实时换贴图。
- **挂件**：`model/vts/items/` 共 17 张透明 PNG：
  `草帽`、`灯笼`、`耳罩毛球左/右`、`工具包`、`狐狸面具`、`葫芦挂件`、`铃铛绳`、`苹果发夹`、`松果左/右`、`糖果袋`、`围巾`、`尾巴光环`、`小披肩`、`叶子发夹`、`月亮发簪`。
- 在 VTS「物品 / Items」面板选择添加自定义 Item → 选择对应 PNG → 调整位置、大小、旋转 → 绑定到当前模型（跟随模型移动）→ 在热键里绑定显隐/锁定。
- 挂件是独立静态图层，不会随服装自动换色或产生布料物理；搭配效果由你手动摆放。

### 4.5 接入 OBS 直播 / 录屏

1. **VTS 输出方式**（任选其一）：
   - 在 VTS 设置中开启虚拟摄像头（Virtual Camera），输出到系统摄像头设备；
   - 或使用 Spout2 输出（需安装 Spout2 / OBS Spout2 插件），可获得透明背景画面；
   - 临时方案：OBS 直接「窗口采集」VTS 窗口，适合快速录屏，透明背景需用色键或改用虚拟摄像头/Spout2。
2. **OBS 设置**：添加「视频采集设备」选择 VTube Studio Virtual Camera（或 Spout2 源）；画面分辨率建议 1920×1080，帧率 30 或 60fps。
3. **透明背景**：在 VTS 中关闭背景（纯色/透明背景选项）后再开启虚拟摄像头或 Spout2；OBS 中相应关闭色键即可。
4. **音频**：OBS 添加「音频输入采集」选择麦克风；先在 VTS 测试口型开合，再在 OBS 混音器确认电平。
5. **试播检查清单**：画面比例是否裁切 → 转头/眨眼/眼珠/嘴型是否跟随 → 热键换表情与动作 → 五套换装切换 → 挂件位置与显隐 → 透明背景边缘 → 录 30 秒回放确认音画同步。

---

## 5. 常见问题排查

| 现象 | 排查方法 |
|---|---|
| 模型列表找不到云果 | 确认整个 `yunguo` 文件夹在 `Live2DModels` 下、层级没有多套一层；刷新模型面板或重启 VTS；检查路径是否选错（Steam 版与文档版两个位置都确认一下）。 |
| 模型卡住不动 | 检查摄像头权限、光线、追踪开关（Face Tracking）；脸正对镜头重新做一次中性表情校准。 |
| 眼珠不跟随 | 确认没有开着 `think` / `sleepy` 等固定视线表情，先切回 `normal`；检查追踪开启与 VTS 预设中的 Eye X / Eye Y 映射。 |
| 眨眼奇怪 / 闭眼上方有黑点 | 确认载入的是最新 v31 基础版 `yunguo`（38 参数 / 35 drawables）；删除旧模型缓存文件夹后重新复制、重新加载。 |
| 换装没反应 | 换装不是参数滑杆：在模型列表切换独立模型，或给「加载模型」绑定热键。 |
| 挂件不跟随 / 找不到 | 在「物品 / Items」里加载 PNG 后，确认已绑定跟随当前模型，并放进视野范围内；部分 VTS 版本需要在物品设置里勾选 follow model。 |
| 透明背景进直播 / 剪辑 | 先在 VTS 关闭背景，再使用虚拟摄像头或 Spout2 输出；窗口采集不能直接带透明通道。 |
| 拍照/录屏卡顿 | 降低图集或渲染分辨率、关闭多余特效；OBS 优先使用硬件编码；关闭不必要的后台程序。 |

---

## 6. 当前模型状态与限制（如实说明）

- **基础版 `yunguo`（v31）**：38 个参数、35 个 drawable、`consistent=True`；37/38 参数有绑定（`ParamGourd` 在当前造型中无驱动目标）；闭眼改为标准上睫毛变形 + 眼眶剪裁，已清除眉层黑点；虹膜视线行程 ±13px / ±8.5px；配套 13 个表情、11 段动作、物理与 `Idle` 待机。
- **四套换装 `yunguo_01–04`**：各自是独立 VTS 模型，配套 13 个表情、11 段动作、`idle` 待机与物理配置；造型与参数细节以各自目录内文件为准。
- **挂件**：`items/` 为 17 张独立透明 PNG，需在 VTS 中手动加载、摆位与绑定，不是模型内部自动换装部件。
- **表情 / 动作范围**：表情与一次性动作优先级高于追踪，会短时间覆盖追踪参数；`think`/`sleepy` 等自带视线参数，属于设计内行为。
- **音色**：教程旁白为云果风格合成音色（按角色设定生成并克隆），非官方配音演员原声；如需官方原声请替换为已授权录音。
- 视频与文档中的 VTS 路径、菜单名称以常见 Windows 版本为例；不同 VTS 版本界面文字可能略有差异。

---

## 7. 视频与工程文件

- 成片：`video/云果Live2D使用教程_云果配音.mp4`
- 外挂字幕：`video/云果Live2D使用教程_云果配音.srt`
- 制作脚本：`video/tutorial/`
  - `storyboard.py`：9 段分镜与完整旁白文案
  - `build_assets.py`：从 live 模型重新渲染基础立绘、五套总览、表情网格与挂件图
  - `render_slides.py`：1920×1080 幻灯片渲染
  - `gen_voice.py`：本地 Fun-CosyVoice3 克隆云果参考音色生成旁白
  - `assemble_video.py`：分镜 + 旁白 + 逐句字幕合成 MP4 / SRT
- 复跑环境：`D:\program\doubao\feiyu\feiyu-voice\venv_cosyvoice\Scripts\python.exe`（含 torch、CosyVoice、Pillow、soundfile、imageio_ffmpeg）
