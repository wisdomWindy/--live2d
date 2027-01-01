# 云果 Live2D 使用教程（2027-01-01）

配套成片：`../云果Live2D使用教程_云果配音.mp4`（1920×1080 / 30fps / H.264 + AAC 44.1k 单声道，7 分 26 秒，85 条字幕），外挂字幕 `../云果Live2D使用教程_云果配音.srt`。
图文说明见 `../../docs/云果Live2D使用教程.md`。

## 9 段分镜
1. `01_opener` 开场与本期内容
2. `02_package` 认识模型包（v31 基础版 38 参数 / 35 部件、四套换装、items 挂件）
3. `03_install` 安装 VTube Studio 与放入模型的两种目录
4. `04_tracking` 面部追踪、校准与参数检查
5. `05_expressions` 13 表情 / 11 动作与热键建议
6. `06_outfits_items` 五套独立模型切换、17 张挂件加载
7. `07_workflow` 六步开播/录屏流程（VTS 输出 → OBS → 试播）
8. `08_faq` 6 条常见问题排查
9. `09_ending` 交付入口与告别

## 音色说明
旁白复用 `../reference/yunguo_ref.wav`（按云果角色设定生成的云果风格音色），用本地 `Fun-CosyVoice3-0.5B-2512` 零样本克隆合成，**非官方配音演员原声**。每段 44.1kHz 单声道，峰值归一 0.97。

## 复跑
环境：`D:\program\doubao\feiyu\feiyu-voice\venv_cosyvoice\Scripts\python.exe`。
1. `build_assets.py`：用 l2dcore（`AL2D_ROOT=D:\program\doubao\mianduoli\tools\vendor\Al2d`）从 live 模型重渲素材 → `assets/`（基础立绘、五套总览、表情九宫格、挂件图鉴）。
2. `render_slides.py`：系统 Python 渲染 9 张 1920×1080 幻灯片 → `slides/`。
3. `gen_voice.py`：合成旁白 → `audio/*.wav`（已存在会跳过）。
4. `assemble_video.py`：幻灯片 + 旁白 + 逐句字幕 PNG overlay 合成 MP4，同时写 SRT；中间文件在 `build/`。

## QC 结果
- 容器时长 00:07:26.63，视频 h264 1920×1080 30fps，音频 aac 44100Hz mono 127kb/s。
- 响度：平均 -19.4 dB，峰值 -0.3 dB。
- 抽帧核对字幕条位于底部留白区 y≈996–1058，不遮挡正文；SRT 85 条与分镜旁白逐句对应。
