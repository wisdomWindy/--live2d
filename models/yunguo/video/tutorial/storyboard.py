# -*- coding: utf-8 -*-
"""云果 Live2D 使用教程 · 分镜脚本（云果风格音色配音）

成片规格：1920x1080 / 30fps / H.264 / AAC 44.1kHz 单声道。
定位：面向使用者的完整上手教程 —— 模型包认识 → 安装与载入 → 面部追踪 → 表情动作热键 →
换装与挂件 → OBS 直播流程 → 常见问题排查 → 交付入口。
事实依据：当前 live 模型 model/vts/yunguo（v31：38 参数 / 35 drawables / 13 表情 / 11 动作 /
物理与待机）与 model/vts/yunguo_01–04、model/vts/items（17 张挂件）。
"""

VIDEO_W = 1920
VIDEO_H = 1080
FPS = 30

SCENES = [
    {
        "id": "01_opener",
        "kind": "opener",
        "badge": "使用教程",
        "title": "云果 Live2D 使用教程",
        "subtitle": "从模型包到 VTube Studio 开播 · 保姆级全流程",
        "visual": "character",
        "bullets": [
            "认识模型包：基础版 + 四套换装 + 17 张挂件",
            "安装载入 → 面部追踪 → 表情动作 → 换装挂件",
            "最后串成可录屏、可直播的 OBS 完整流程",
        ],
        "narration": "你好呀，我是云果，星布谷地的种植家！今天这期是我的 Live2D 使用教程。不讲复杂的建模，只讲拿到模型包以后，怎么一步一步在 VTube Studio 里把我用起来。我们会从认识文件开始，接着安装载入、打开面部追踪，再配置表情、动作、热键和挂件，最后串成一套可以录屏、可以直播的完整流程。要得，我们开始吧！",
    },
    {
        "id": "02_package",
        "kind": "step",
        "badge": "认识文件",
        "title": "先认识模型包",
        "subtitle": "每个模型文件夹都要整体保留，入口是 *.model3.json",
        "visual": "package",
        "bullets": [
            "基础版 yunguo：v31 新绑定，38 参数 / 35 个绘制部件，闭眼与眼球跟随已重做",
            "四套换装：yunguo_01 竹露园丁、02 苹果祭、03 炉边暖冬、04 星露夜话",
            "每个模型目录自带 moc3、4096 贴图、cdi3 / physics3、13 表情、11 动作、待机与 VTS 预设",
            "items/：17 张透明 PNG 挂件，作为 VTS 自定义 Item 使用",
        ],
        "narration": "先来认识模型包。基础版文件夹叫 yunguo，这是最新的 v31 绑定，一共三十八个参数、三十五个绘制部件，闭眼和眼球跟随都重新做过。旁边四个文件夹是四套换装：竹露园丁、苹果祭、炉边暖冬、星露夜话，每一套都是能单独加载的模型。每个文件夹里的内容必须整体保留，不能只拿一个 moc3 文件，贴图、model3 入口、表情、动作、物理和 VTS 预设都在里面。另外还有一个 items 文件夹，放了十七张透明底挂件图。载入模型时，认准每个文件夹里的 model3 点 json 文件。",
    },
    {
        "id": "03_install",
        "kind": "step",
        "badge": "安装载入",
        "title": "安装 VTube Studio 并放入模型",
        "subtitle": "整文件夹复制进 Live2DModels，不要拆散内部文件",
        "visual": "install",
        "bullets": [
            "① Steam 搜索安装 VTube Studio，免费基础版即可",
            "② 打开 VTS 模型目录：Steam 安装目录下 VTube Studio_Data\\StreamingAssets\\Live2DModels",
            "③ 或使用文档目录：文档\\VTube Studio\\Live2DModels",
            "④ 把 yunguo 与 yunguo_01–04 五个文件夹整个复制进去",
            "⑤ 启动 / 重启 VTS → 模型面板刷新 → 选 yunguo.model3.json 载入",
        ],
        "narration": "准备好文件，就去 Steam 搜索安装 VTube Studio，基础版免费，已经够用了。接着找到它的模型目录：Steam 版一般在 Steam 安装目录下，VTube Studio 下划线 Data、StreamingAssets、Live2DModels；如果你用的是文档目录版，就在文档里的 VTube Studio、Live2DModels。把 yunguo 和 yunguo 零一到零四这五个文件夹整个复制进去，内部结构不要打乱。启动或者重启 VTS，在左侧模型面板刷新一下，选中基础版 yunguo，点开 yunguo 点 model3 点 json，我就会出现在画面里啦。",
    },
    {
        "id": "04_tracking",
        "kind": "step",
        "badge": "面部追踪",
        "title": "打开追踪与校准",
        "subtitle": "先校准，再检查转头、眨眼、眼珠、嘴型与物理",
        "visual": "tracking",
        "bullets": [
            "模型面板打开摄像头 / Face Tracking，首次允许摄像头权限",
            "脸正对镜头、自然睁眼闭嘴，做一次中性表情校准",
            "转头、眨眼、眼珠跟随、嘴巴开合、眉毛实时驱动；耳朵尾巴辫子随物理轻摆",
            "麦克风口型同步（LipSync）可打开，适合口播与唱歌直播",
            "注意：think / sleepy 等表情会固定视线，切回 normal 恢复跟随",
        ],
        "narration": "模型载入之后，第一步先打开面部追踪。第一次使用要允许摄像头权限，然后脸正对镜头，自然睁眼、闭上嘴巴，做一次中性表情校准。校准好以后，转头、眨眼、眼珠跟着你转、嘴巴开合和眉毛都会实时动起来，耳朵、尾巴和辫子也会跟着物理轻轻摆动。如果要做口播或者唱歌直播，可以把麦克风嘴型同步也打开。这里提醒一句：思考、害羞、困倦这类表情自带固定视线，使用的时候眼珠不会跟随摄像头，切回 normal 表情就恢复跟随了。",
    },
    {
        "id": "05_expressions",
        "kind": "step",
        "badge": "表情动作",
        "title": "13 个表情、11 段动作与热键",
        "subtitle": "在 VTS 热键设置里，把常用表情 / 动画 / 模型加载分别绑键",
        "visual": "expressions",
        "bullets": [
            "表情：normal、blink、smile、surprised、shy、angry、sad、wink、sleepy、think、excited、pout、curious",
            "动作：Idle、TapBody、ShakeHead、Wave、Nod、AngryShake、Dance、Yawn、LookAround、Excited、Greet",
            "Idle 为自动待机；Greet / Wave 会抬起手臂挥手",
            "表情与一次性动作优先级高，播完自动回到追踪状态",
        ],
        "narration": "表情和动作都已经配齐了。表情一共十三个：normal、blink、smile、surprised、shy、angry、sad、wink、sleepy、think、excited、pout 和 curious。动作一共十一段：Idle、TapBody、ShakeHead、Wave、Nod、AngryShake、Dance、Yawn、LookAround、Excited 和 Greet。打开 VTS 的热键设置，给常用的表情和动画分别绑一个键，比如按 G 打招呼，按 W 挥手，按空格眨眼笑。Idle 是自动待机动画；Greet 和 Wave 会抬起手臂挥手。要注意，表情和一次性动作的优先级比面部追踪高，播放完会自动回到追踪状态。",
    },
    {
        "id": "06_outfits_items",
        "kind": "step",
        "badge": "换装挂件",
        "title": "五套模型切换与 17 件挂件",
        "subtitle": "换装 = 切换独立模型；挂件 = VTS 物品面板加载 PNG",
        "visual": "outfits_items",
        "bullets": [
            "换装不是参数滑杆：在模型列表切换 yunguo、yunguo_01–04 五个独立模型",
            "建议给五套模型分别绑定加载热键，直播时一键换装",
            "items/ 里 17 张透明 PNG：草帽、狐狸面具、围巾、灯笼、月亮发簪、尾巴光环等",
            "在 VTS「物品 / Items」加载为自定义 Item，调好大小位置，绑定跟随模型并设显隐热键",
        ],
        "narration": "再来讲换装和挂件。VTube Studio 一个模型只读取一个 moc3，所以换装不是拉滑杆，而是在模型列表里切换五个独立模型。建议给基础版和四套换装分别绑一个加载热键，直播的时候按一下就能换衣服。挂件则是在 VTS 的物品面板里加载 items 文件夹里的透明 PNG，作为自定义 Item 添加进来，然后调整大小和位置，绑定跟随模型，再绑一个显隐热键。像草帽、狐狸面具、围巾、灯笼、月亮发簪、尾巴光环这些，一共十七件，都可以自由搭配。",
    },
    {
        "id": "07_workflow",
        "kind": "workflow",
        "badge": "完整流程",
        "title": "从打开 VTS 到开播：六步走通",
        "subtitle": "照着顺序做一遍，就能在直播或录屏里用起来",
        "visual": "workflow",
        "steps": [
            ("01", "启动 VTS", "打开 VTube Studio，在模型面板载入基础版云果"),
            ("02", "校准追踪", "打开 Face Tracking，正对镜头做中性表情校准，检查转头 / 眨眼 / 眼珠 / 嘴型"),
            ("03", "绑定热键", "在热键设置里绑定常用表情、动作，以及五套模型的加载 / 切换"),
            ("04", "添加挂件", "物品面板加载 items/*.png，调整大小位置，绑定跟随模型和显隐热键"),
            ("05", "接入 OBS", "VTS 打开虚拟摄像头或 Spout2；OBS 添加视频采集设备 / 窗口采集 / Spout2"),
            ("06", "试播开播", "打开麦克风口型同步，试播 30 秒，确认画面比例、眨眼、口型和热键后开播"),
        ],
        "narration": "现在把整个使用流程串起来。第一步，启动 VTube Studio，载入基础版云果。第二步，打开面部追踪，完成校准，检查转头、眨眼、眼珠和嘴巴。第三步，在热键设置里绑好表情、动作和五套换装的快捷键。第四步，按需要加载挂件，调好位置并绑定跟随。第五步，打开 VTS 的虚拟摄像头或者 Spout2 输出；在 OBS 里添加视频采集设备，选 VTS 虚拟摄像头，或者用窗口采集，也可以装 Spout2 插件拿透明背景。最后挂上麦克风，开启嘴型同步，试播三十秒，确认画面比例、眨眼、口型和热键都正常，就可以开播啦。",
    },
    {
        "id": "08_faq",
        "kind": "faq",
        "badge": "排查手册",
        "title": "常见问题排查",
        "subtitle": "遇到问题先对照这六条，大部分情况不用重装",
        "visual": "faq",
        "faq": [
            ("模型列表里找不到云果", "确认 yunguo 整个文件夹已放进 Live2DModels、层级没有多套一层；刷新列表或重启 VTS。"),
            ("模型卡住不动", "检查摄像头权限、光线和追踪开关；脸正对镜头重新做一次中性表情校准。"),
            ("眼珠不跟随我的手", "确认没开着 think / sleepy 等固定视线表情，切回 normal；检查 Eye X / Eye Y 映射与追踪开关。"),
            ("眨眼奇怪或闭眼有黑点", "确认载入的是最新 v31 基础版模型；删除旧缓存后重新加载 yunguo.model3.json。"),
            ("按换装没反应", "换装是切换模型，不是拉参数滑杆；在模型面板手动切换或给模型加载绑定热键。"),
            ("要透明背景进直播 / 剪辑", "在 VTS 关闭背景，用虚拟摄像头或 Spout2 输出；OBS 选择对应采集源"),
        ],
        "narration": "最后是常见问题排查。第一，模型列表里找不到云果，检查文件夹是不是整个复制进了 Live2DModels，层级有没有多套一层，然后刷新或者重启 VTS。第二，模型卡住不动，先看摄像头权限、光线和追踪开关，再做一次校准。第三，眼珠不跟随，确认当前没有开着 think、sleepy 这类固定视线的表情，切回 normal，再检查 Eye X 和 Eye Y 映射是否启用。第四，眨眼奇怪或者有黑点，请确认载入的是最新 v31 基础版并重新加载。第五，换装没反应，记住换装是切换模型。第六，要透明背景进直播或剪辑，在 VTS 里关掉背景，用虚拟摄像头或者 Spout2 输出。",
    },
    {
        "id": "09_ending",
        "kind": "end",
        "badge": "交付入口",
        "title": "现在就差你开播啦",
        "subtitle": "模型入口、四套换装、挂件与图文说明都在项目目录里",
        "visual": "end",
        "bullets": [
            "基础版入口：model/vts/yunguo/yunguo.model3.json",
            "四套换装：model/vts/yunguo_01 – yunguo_04（各自独立加载）",
            "透明挂件：model/vts/items/（17 张 PNG）",
            "图文说明：docs/云果Live2D使用教程.md",
            "配音说明：云果风格合成音色，非官方配音演员原声",
        ],
        "narration": "好啦，这就是云果 Live2D 的完整使用流程。模型入口在 model 目录的 vts、yunguo、yunguo 点 model3 点 json，四套换装和十七张挂件都在旁边，详细图文说明放在 docs 目录的云果 Live2D 使用教程文档里。把这套流程跑一遍，你就能在 VTube Studio 和 OBS 里带着我直播和录视频啦。我是云果，我们下次再见，要得嘛！",
    },
]
