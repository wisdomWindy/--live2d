# 云果 VTube Studio 模型（五套）

更新：2027-01-01（基础版 v31；四套换装 v29）

`model/vts/` 当前只保留五套 VTS 运行时模型、17 张挂件与可追溯源文件：

| 文件夹 | 造型 | 绘制部件 / 参数 | moc3 大小 | 表情 / 动作 |
|---|---|---:|---:|---:|
| `yunguo/` | 基础版（v31，按实机视频重做并重绑眼眉） | 35 / 38 | 1,155,456 B | 13 / 11 |
| `yunguo_01/` | 01 竹露园丁（v29） | 35 / 45 | 869,056 B | 13 / 11 |
| `yunguo_02/` | 02 苹果祭（v29） | 35 / 45 | 891,776 B | 13 / 11 |
| `yunguo_03/` | 03 炉边暖冬（v29） | 35 / 45 | 887,744 B | 13 / 11 |
| `yunguo_04/` | 04 星露夜话（v29） | 35 / 45 | 876,736 B | 13 / 11 |

五套均包含：4096×4096 单图集 `*.4096/texture_00.png`、入口 `*.model3.json`、`*.cdi3.json`、`*.physics3.json`、`*.vtube.json`、`expressions/` 13 个 `.exp3.json`、`motions/` 11 个 `.motion3.json`、`animations/idle.motion3.json` 自动待机动画。

## 基础版 v31（当前建议优先使用）

- 造型依据《星布谷地》实机视频重画：白色短袖中式上衣、青绿背带短裤与熊口袋、深棕四肢、橙护腕、橙/青绿袜套、米白鞋，无腰间葫芦。
- 38 个参数（37 个有绑定，`ParamGourd` 在当前造型无驱动目标）、35 个可绘制部件；13 个表情、11 段动作、物理与待机动画齐备。
- 闭眼采用 Live2D 标准变形：眼眶剪裁开口 `eye-mask` 收拢 + 上睫毛 `eye-lid` 逐列下移到下眼睑位置，隐藏旧眼睑皮肤层 `eyelid-skin` 并露出 `face` 脸皮；闭眼线落在下眼睑，不再出现在眼睛中央。
- 已清理 `eyebrow-l/r` 贴图自带的深色小点（闭眼后不再浮出黑点）。
- 眼球跟随行程已加大：`ParamEyeBallX` 约 ±13 px、`ParamEyeBallY` 约 +8.5 / −8.5 px。
- 可编辑源在 `source/`：`yunguo_natural_v31_layers.psd`、`yunguo_natural_v31.cmo3`（旧版本保留用于追溯）。

## 四套换装（v29）

四套换装是**独立模型**（不是基础版里的换装滑杆），各自带独立 moc3、图集、45 参数/35 绘制部件、13 表情、11 动作、物理与待机；造型未按实机逐套重画，沿用 v29 外观与绑定。源文件在各自 `source/` 下（`*_layers.psd` / `*.cmo3`）。

## 挂件

`items/` 为共享挂件资源：17 张透明 PNG（草帽、灯笼、耳罩毛球左/右、工具包、狐狸面具、葫芦挂件、铃铛绳、苹果发夹、松果左/右、糖果袋、围巾、尾巴光环、小披肩、叶子发夹、月亮发簪），在 VTS「物品 / Items」中加载为独立 Item；其源文件位于 `items/source/`。

## 安装

1. 将对应模型文件夹（`yunguo`、`yunguo_01`～`yunguo_04`）整体复制到 VTS 模型目录：
   - Steam：`VTube Studio_Data\StreamingAssets\Live2DModels\`
   - 或 VTS 使用的 `文档\VTube Studio\Live2DModels\`
2. 保持文件夹内 `*.4096/`、`expressions/`、`motions/`、`animations/` 与入口 `*.model3.json` 的相对位置不变；不要只拷贝 `moc3`。
3. 重启 VTS，或在「模型 / Models」面板刷新后重新加载对应模型；已加载的模型需要重新选择一次模型才会读取新的 `moc3 / texture / cdi3 / physics3`。

## 热键、动作与表情

在 VTS 左上角**场记板图标（Hotkey Settings & Expressions）**中新增热键：

- 表情：选择「切换按键表情 (exp3)」，可选 `normal / blink / smile / surprised / shy / angry / sad / wink / sleepy / think / excited / pout / curious`（文件名 `expr_*.exp3.json`）。
- 动作：选择「播放动画 (motion3)」，可选 `Idle / TapBody / ShakeHead / Wave / Nod / AngryShake / Dance / Yawn / LookAround / Excited / Greet`（文件名 `*.motion3.json`）。
- 待机：选择「更改待机动画 (motion3)」，选 `Idle`；`*.vtube.json` 中 `IdleAnimation = idle.motion3.json`。

`yunguo` 基础版为 38 参数模型，`yunguo_01`～`yunguo_04` 为 45 参数模型，预设和动作命名不要混用；`think`、`sleepy` 等表情自带视线参数，切回 `normal` 恢复摄像头眼珠跟随。

## 已知说明

- 以上结果来自 Live2D Cubism Core 离线加载与渲染验收（五套 `consistent=true`、13 表情、11 动作、引用零缺失），并已同步到本机 live 目录；未在仓库内附带 VTS 实机截图的新一轮验收。
- 详细使用流程、OBS 开播与常见问题见 [`docs/云果Live2D使用教程.md`](../../docs/云果Live2D使用教程.md)（仓库路径 `models/yunguo/docs/云果Live2D使用教程.md`）与配套教程视频。
- 角色二创 IP、AI 底图条款与 Live2D Cubism 商用许可仍需按项目授权台账核验。
