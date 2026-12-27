# 云果 Live2D 模型说明视频（云果音色配音）

## 成片
- `云果Live2D模型说明_云果配音.mp4`
- 规格：1920×1080 / 30fps / H.264 / AAC 44.1kHz 单声道，时长 4 分 37 秒（277.4s），约 12.8 MB。
- 字幕：画面底部内嵌字幕条；另附独立 `云果Live2D模型说明_云果配音.srt`（30 条，按旁白句切分，可上传 B 站/抖音作外挂字幕）。
- QC：音轨峰值 0.956、削波比 0.00%、静音比 26.3%（<60%）；画面无遮挡溢出（已抽帧核对）。

> 状态注记（2026-12-27 后续）：本片录制于 01–04 导出 moc3 之前，片中第 3/5/7 段提到的“01–04 待导出 / 未导出 moc3”为当时状态；本轮已补齐 01–04 的 2048 纹理集、moc3 与 `model/vts/yunguo_01–04/` VTS 包（见 `docs/VTS_使用说明.md` 与根 `README.md` 第十一节）。成片与字幕未重录，下文内容结构保留录制时的分镜记录。

## 内容结构（8 段）
1. 开场：云果自我介绍 + 本期主题（模型包内容 / VTS 打开方法 / 当前不足）
2. 造型与分层：v2 基础立绘 1373×1717 + 四套换装（竹露园丁/苹果祭/炉边暖冬/星露夜话）+ 配饰图鉴，21–27 层拆分
3. Cubism 工程与 moc3 导出：5 个 `.cmo3`，基础版 2048 图集 + `yunguo.moc3`（SDK 4.2）+ cdi3 + model3
4. VTube Studio 打开方法：安装 → 复制 `model/vts/yunguo` 到 Models → 选 `yunguo.model3.json` → 面部追踪
5. 换装与换装饰：换装=独立模型切换（01–04 待导出）；装饰=17 张 `items/` PNG 作 VTS Item
6. 表情与动作：5 个 exp3（normal/blink/smile/surprised/shy）+ 3 个 motion3（Idle/TapBody/ShakeHead），物理待生成
7. 目前的限制：导出链路已打通，参数→变形器关键帧绑定未写入；物理未生成；01–04 未导出 moc3；本机未装 VTS 未实机验证
8. 下一步与结尾：补绑定 → 生成物理 → 重导五套 moc3；入口与文档路径；云果告别

## 配音说明（云果音色）
- 无公开官方中文语音素材可用：日配为矢野妃菜喜，社区对国配的描述是「软软的声线、带点川味」、性格腼腆害羞的种植家。
- 因此先用在线文生音频（`text_to_audio_plus`）按云果角色设定生成 9.23s 试音：软糯清甜少女音、略带奶气与腼腆、轻微四川口音、语速稍慢；粗测 F0 中位约 329Hz。裁剪保存为 `reference/yunguo_ref.wav`。
- 其余 8 段旁白用本地 `Fun-CosyVoice3-0.5B-2512` 零样本克隆该参考音色（脚本 `gen_voice.py`），保证全片音色一致；每段 44.1kHz/单声道/PCM16，峰值归一 0.97。
- 注意：这是按角色设定生成/克隆的「云果风格音色」，不是官方配音演员原声。

## 工程文件
- `storyboard.py`：8 段分镜、要点与完整旁白文案。
- `render_slides.py`：Pillow 渲染 1920×1080 幻灯片（暖奶油/橘红/青绿配色，含云果立绘、五套总览、Cubism 实拍截图、挂件图鉴）→ `slides/`。
- `gen_voice.py`：本地 CosyVoice3 克隆云果参考音色生成旁白 → `audio/`。
- `assemble_video.py`：幻灯片 + 旁白 + 底部字幕条，逐段编码后 concat 成片。
- `assets/`：立绘、五套总览、Cubism 截图、挂件图鉴拼图。

## 复跑
- 环境：`D:\program\doubao\feiyu\feiyu-voice\venv_cosyvoice\Scripts\python.exe`（torch 2.10+cu128，含 imageio_ffmpeg、Pillow、soundfile）。
- 顺序：`render_slides.py`（用系统 Python 即可）→ `gen_voice.py`（已存在 wav 自动跳过）→ `assemble_video.py`。
- 说明：渲染配音时机器上同时有 LoRA 训练占用 GPU，单段约 30–40s。