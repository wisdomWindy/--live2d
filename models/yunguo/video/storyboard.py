# -*- coding: utf-8 -*-
"""云果 Live2D / VTube Studio 模型说明视频 · 分镜脚本（云果音色配音）。

成片规格：1920x1080 / 30fps / H.264 / AAC 44.1kHz 单声道。
结构：开场 → 造型与分层 → Cubism 工程与导出 → VTS 打开方法 → 换装与装饰 → 表情与动作 → 当前限制 → 下一步与结尾。
事实依据：项目 README.md 第十/十一节、docs/VTS_使用说明.md。
"""

VIDEO_W = 1920
VIDEO_H = 1080
FPS = 30

SCENES = [
    {
        "id": "01_opener",
        "kind": "opener",
        "badge": "开场",
        "title": "云果 Live2D 模型说明",
        "subtitle": "星布谷地 · 官方毛绒狐风 v2 · VTube Studio 基础版",
        "visual": "character",
        "bullets": [
            "讲解形象：星布谷地「云果」二创近似模型",
            "本期讲清楚：模型包里有什么、怎么在 VTube Studio 打开、现在还差什么",
        ],
        "narration": "你好呀，我是云果，星布谷地的种植家！今天想带你看看我的 Live2D 模型。这是一套按照《星布谷地》形象重新校正过的二创近似造型，毛茸茸的橘红绒毛、奶白色的脸和爪子、青绿背带围裙，还有一条蓬松的大尾巴。接下来我会讲讲这个模型包里都有什么，怎么在 VTube Studio 里打开，以及现在还差哪些地方没做完。要得，我们开始吧！",
    },
    {
        "id": "02_design",
        "kind": "step",
        "badge": "造型",
        "title": "五套造型与分层",
        "subtitle": "1373×1717 透明底立绘 · 每套拆成 21–27 个独立部件",
        "visual": "overview",
        "bullets": [
            "基础立绘＋四套换装：01 竹露园丁、02 苹果祭、03 炉边暖冬、04 星露夜话，外加配饰图鉴",
            "由后到前逐层拆分：尾巴、腿、围裙、手臂、耳朵、辫子、眉毛、眼睛、鼻子、嘴巴、腮红",
            "每套 PSD 拼回原图逐像素比对，无空层、无缺层",
        ],
        "narration": "先看造型。基础立绘是一千三百七十三乘一千七百一十七的透明底大图。除了基础版，我们还画了四套换装：竹露园丁、苹果祭、炉边暖冬、星露夜话，外加一本配饰图鉴。每一套都拆成了二十一到二十七个独立部件，从尾巴、腿、围裙，到耳朵、辫子、眉毛、眼睛、嘴巴都有单独的透明图层，拼回去和原图逐像素比对过，没有缺层。",
    },
    {
        "id": "03_cubism",
        "kind": "step",
        "badge": "工程",
        "title": "Cubism 工程与 moc3 导出",
        "subtitle": "Live2D Cubism Editor 5.3.05 FREE（免费版）",
        "visual": "cubism",
        "bullets": [
            "五套分层 PSD 都已导入 Cubism，保存为 5 个 .cmo3 可编辑工程",
            "基础版已建 2048 纹理图集，并真实导出 yunguo.moc3（SDK 4.2 / MOC3 v4）",
            "同时导出贴图、参数表 yunguo.cdi3.json 与 model3 配置",
        ],
        "narration": "这些分层文件既是 PSD，也都导进了免费的 Live2D Cubism Editor 五点三点零五版，保存成了五个可以继续编辑的工程文件。基础版已经建好两千零四十八的纹理图集，并且真正导出了运行时文件：yunguo 点 moc3，版本是 SDK 四点二，还附带贴图、cdi3 参数表，以及 VTube Studio 读取的 model3 配置文件。",
    },
    {
        "id": "04_vts",
        "kind": "step",
        "badge": "使用",
        "title": "在 VTube Studio 里打开",
        "subtitle": "三步把模型放进 VTS",
        "visual": "character",
        "bullets": [
            "① 在 Steam 安装 VTube Studio（基础版免费）",
            "② 把 model/vts/yunguo 整个文件夹复制进 VTS 的 Models 目录",
            "③ 打开 VTS → 模型面板 → 选中 yunguo.model3.json 载入",
            "④ 开启面部追踪，角度、眼睛和嘴巴参数由摄像头实时写入",
        ],
        "narration": "想在 VTube Studio 里看到我，只需要三步。第一步，在 Steam 安装 VTube Studio，基础版免费。第二步，把模型包里的 yunguo 文件夹整个复制进 VTube Studio 的 Models 目录。第三步，打开 VTube Studio，在模型面板里选中 yunguo 的 model3 点 json 文件，我就会出现啦。之后打开面部追踪，角度、眼睛和嘴巴的参数就会由摄像头实时写入。",
    },
    {
        "id": "05_outfits_items",
        "kind": "step",
        "badge": "换装",
        "title": "换装与换装饰",
        "subtitle": "换装＝切换独立模型；装饰＝VTS Item 透明挂件",
        "visual": "items",
        "bullets": [
            "VTS 一个模型只认一个 moc3：每套服装单独导出模型，在列表里点选切换",
            "目前只有基础版导出了 moc3，01–04 四套还在 .cmo3 工程里，下一轮补导出",
            "items/ 目录备好 17 张透明 PNG 挂件：草帽、狐狸面具、围巾、灯笼、月亮发簪、尾巴光环……",
            "在 VTS 作为 Item 加载，可绑定跟随模型，并用热键一键显隐",
        ],
        "narration": "再说换装和换装饰。VTube Studio 一个模型只认一个 moc3，所以换装要靠切换模型：每套衣服单独导出一个模型，在列表里点一下就能换。不过现在还只导出了基础版，另外四套还在工程文件里，下一轮补导出。换装饰就简单多了：挂件目录里准备了十七张透明底的配饰图，像草帽、狐狸面具、围巾、灯笼、月亮发簪都有，在 VTube Studio 里作为 Item 加载，就能挂在我身上，还可以绑热键一键显示或者隐藏。",
    },
    {
        "id": "06_expr_motion",
        "kind": "step",
        "badge": "表情动作",
        "title": "表情与动作配置",
        "subtitle": "5 个表情 · 3 段动作 · 物理待生成",
        "visual": "expressions",
        "bullets": [
            "表情（.exp3.json）：normal 正常、blink 眨眼、smile 微笑、surprised 惊讶、shy 害羞",
            "动作（.motion3.json）：Idle 待机呼吸、TapBody 点头、ShakeHead 摇头",
            "在 VTS 里给表情和动作绑上快捷键即可调用",
            "耳朵 / 尾巴 / 辫子 / 头发的物理摆动文件尚未生成",
        ],
        "narration": "表情和动作也配好了。表情有五个：正常、眨眼、微笑、惊讶和害羞；动作有三段：待机呼吸、点头和摇头，文件都按标准格式写好了，在 VTube Studio 里给它们绑上快捷键就能调用。耳朵、尾巴、辫子和头发的物理摆动文件还没有生成，要等绑定完成之后再补上。",
    },
    {
        "id": "07_limits",
        "kind": "step",
        "badge": "如实说明",
        "title": "目前的限制",
        "subtitle": "导出链路已打通，参数绑定尚未完成",
        "visual": "character",
        "bullets": [
            "已打通：分层 PSD → Cubism 工程 → 2048 图集 → moc3 导出 → VTS model3 包",
            "待补齐：参数到变形器的关键帧绑定还没写入，能加载显示，但摄像头追踪、表情与动作暂无明显形变",
            "physics3.json 物理未生成；01–04 换装还没导出 moc3",
            "本机尚未安装 VTube Studio，暂未做 VTS 实机载入测试",
        ],
        "narration": "这里也要老实交代目前的不足。模型的导出链路已经打通了，但是参数到变形器的关键帧绑定还没有写进去。也就是说，现在在 VTube Studio 里能加载、能看到我，但转动摄像头或者播放表情动作，暂时还不会出现明显的形变。物理也还没生成，四套换装也还没导出 moc3；另外这台电脑上还没装 VTube Studio，所以还没有做真正的实机载入测试。",
    },
    {
        "id": "08_next",
        "kind": "step",
        "badge": "下一步",
        "title": "接下来要做的事",
        "subtitle": "补绑定 → 生成物理 → 重导五套 moc3",
        "visual": "end",
        "bullets": [
            "① 在 Cubism 完成角度、眼睛、嘴巴、呼吸的关键帧绑定",
            "② 生成耳朵、尾巴、辫子、头发的物理摆动",
            "③ 重新导出五套服装的 moc3，并补齐各自 model3 配置与挂件绑定",
            "入口：model/vts/yunguo/yunguo.model3.json ｜ 说明：docs/VTS_使用说明.md",
        ],
        "narration": "接下来的计划很明确：先在 Cubism 里把角度、眼睛开合、嘴巴开合和呼吸的关键帧补上，再生成耳朵和尾巴的物理，然后把五套服装全部重新导出成 moc3，就能在 VTube Studio 里实现完整的换装、挂件加表情动作啦。模型的入口文件和详细说明都放在项目里，链接在画面下方。谢谢你陪我看完我的模型，我是云果，我们下次再见，要得嘛！",
    },
]