# Visual Expression V3 与 CosyVoice 正式生产实证

同步并核对的基线为 origin/main 的 364b6a11e39ddafd26cd86af24784a6543e60611。开始时工作区干净。数据采集日期为 2026-12-03。

## CODE_FIXED 与 INTEGRATED

| 基线查到的原因 | 本轮实际改动 |
| --- | --- |
| Episode 和 Blueprint 各有正式旁白入口。Neil 与单集、测量、QA、试音审批和配乐耦合。CosyVoice 本地 worker 借用 Neil 响度配置及回退。 | 两入口共用 directed_narration.measure_production。去掉 HTTP 合成、凭据读取、原语音选择及整轨回退。历史回执可核验，新任务使用通用旁白技术核验。 |
| 实际模型和动作由单集决定。资产转换能力仍需要同型号外观、内部结构和许可。TT-02R 的实测合规模型是转向替换件，与差速器核心运动分属两条功能链。 | 产品研究在型号确定后搜索原厂多角度、备件和 STEP。沿同一套模型授权、零件映射及源依赖。脚轮按原厂目录重建，标明教学装配和定性试验范围。 |
| EEVEE 已有 PBR 和相机路径。扳手各镜由单集脚本构建，使用相近背景和灯位。路径只能执行给定视点，仍需创作明确的观察目标、关键动作及尺度变化。 | Episode 场景和 Blueprint 灯光共享工作台、内部检查和实验布光。用主体尺度定位反射和填充。脚轮用完整使用动作、轴向展开、接触、回转和试验表达不同发现。 |
| 放映机已有准确的间歇动作和连续视点。张紧轮是静态台架的偏置摆臂，实车受力缺证。音乐实验的切点及节拍检测可用于普通影片复查。 | 扳手微距跟住顶块。脚轮转向前后保留同一偏心投影。张紧轮跟随移动轴心，在已核证回程的机械帧加合成拟音。沿用原 EEVEE Metal 画质档及串行锁。 |

模型以 24 kHz 生成，48 kHz 单声道 PCM 按实测样本摆放，字幕共享样本时钟。缓存绑定模型文件、运行代码、依赖、参考、文本、实际导演控制及处理配置。旧缓存留档。语句超槽保留已完成的音频，改句后按实际样本重排。峰值过高时在整数 PCM 写入前预留余量，回执记录原峰和所用增益。Episode 的 MP4 证据绑定实际话语 PCM、字幕、AAC 包、模型及参考身份。 [共享合成入口](../../mechanical_video_next/directed_narration.py) · [媒体核验](../../mechanical_video_next/audio_acceptance.py) · [正式配置](../../config/voice-profile.json)

模型为 Fun-CosyVoice3-0.5B-2512。Hugging Face 发布元数据经镜像读取，许可证为 Apache 2.0，修订为 29e01c4e8d000f4bcd70751be16fa94bf3d85a18。本地模型来自 ModelScope 发布。实际 llm.pt SHA-256 为 69f43bd545131c30e98947fb360ea8b4dc9916d8e83dded7757c7ea4f5a24970，flow.pt 为 a6fab32a7825e5b0bc855ddd948f8db9370b0a786fbc249caa4595e95b608e4b，与实际下载清单一致。

固定参考 junge-formant-v1.wav 来自原创普通话文案和 eSpeak NG 1.51 男声形态合成，SHA-256 为 54451a07bd58e7dda852664abd4c34a9deb89f0a79e28a78945ec5db69462844。历史 Tingting 参考的记录限本地比较。本次来源依据为合成参考及 Apache 2.0 模型，未使用真人录音。 [模型发布页](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512) · [代码许可证](https://github.com/FunAudioLLM/CosyVoice/blob/main/LICENSE) · [参考生成](../../scripts/prepare_voice_reference.py)

## A 配音 MEDIA_VERIFIED

从扭矩扳手的实际历史 Neil 旁白摘取六句 PCM，以同文本生成自然和导演式版本。采用相同句间间隔和响度目标。自然版与导演版实测语音分别为 20.729 秒和 22.116 秒，推理约 123.45 秒和 126.94 秒，实时率 5.96 与 5.74。两路共用一次 10.61 秒模型初始化，峰值进程 RSS 5.74 GB。最早 CPU 探针初始化 26.65 秒，单句 17.84–22.53 秒，峰值 RSS 5.35 GB。M3 主机的 PyTorch MPS 张量探针通过，当前 CosyVoice 上游入口选择 CPU 或 CUDA，实际生产用 CPU。

导演版采用 inference_instruct2，使用独立自然语言提示与语速。V7 试听测得 −16.16 iLUFS、−3.37 dBTP。SenseVoiceSmall 给六句中两句返回转写差异，涉及力矩和加力，留作听审定位。开场问句和数字单位另有实测段，二十牛米一句无历史同词 Neil 音频。自然度、声音连续性、具体发音及主观优劣为 UNKNOWN。可播放媒体和实际运行数据在 output/visual-expression-v3/voice。

## B 扭矩扳手 MEDIA_VERIFIED

使用历史 MP4 的开场约 1.17–4.67 秒和触发约 33.3–36.8 秒。原片 SHA-256 为 cb4c0abfcd4b6647adf1bedd07ef22e1fb5c7070baf85c710d1822bee57ec607。左侧用原编码媒体并保留原字幕。右侧使用原动作、对应源帧及 V3 布光，10 fps 采样后转成 30 fps。两路共享原音轨，右侧窗口是降低分辨率的 EEVEE 采样，70 帧耗时 39.01 秒。

开场对照的 1.7 秒抽帧可见暖工作面、管身沿轴反射及蓝握套与棘轮头更明确的边缘。触发对照的 2.0 秒抽帧同时可辨尾柄、顶块棱边及止挡邻接关系。外形继续参照 TW-5.2，内部是定性结构。两个动态对照为 output/visual-expression-v3/torque/visual-ab-0.mp4 与 visual-ab-2.mp4。另有 cosyvoice-visual-sample.mp4，使用新画面、实际 CosyVoice 和 V7。

## C 新片

从开放选题入口读取历史及候选，再对脚轮查重。涡旋压缩机原厂资源返回 403，脚轮原厂已提供外观、转向机构及推车布置资料。使用 Blickle LE 冲压叉架、双滚道、镀锌及偏心距资料。未取得与同一 SKU 对应的装配 CAD。胎面和轮芯材质、装配几何与滚珠排布按所见范围重建及示意。当前未取得可同页核查的低粉高播样本、粉丝分层及平台反馈。 [选题研究](../../productions/swivel-caster/research.md)

70.3 秒完整三维分为推车使用、两根转轴、装配展开、接触、回转、同条件实验及应用。开场和结尾用暖工作面，内部用冷色检查布光，两个偏心试件共享相同试验布光。回转刻意保留轮轴相对竖直轴的移动，用转向投影确认经过支点两边。约 42.6 秒合成拟音绑定相邻的 Blender 求值帧。独立程序核对转向轴、轮轴偏心矢量及胎面位置。

首次预演后改了四镜，复用三镜。开场退出一点以显示胎面和车底，轴向拆解重新纳入固定板，俯视回转和并排试验改为顶板上投影并提高对比度。声音首次检测到返场首句 5.210 秒超过 4.467 秒槽。改写单句后实测 2.805 秒。十四句在高清入口全部缓存命中，时间轴摆放约 3.22 秒。成功语句实测推理 17.57–35.90 秒，峰值 5.24 GB。

实际复修预演为 output/swivel-caster/推车掉头为什么轮子先拐一下-复修-preview-7.mp4，SHA-256 为 9c5a219f3d5ae17a992eddb50364ed82b537cfdf5b87ab6771f0fb683a014730。手机输出和 Producer 记录在 work/swivel-caster/episode/preview。复修预演测得 −17.09 iLUFS、−2.81 dBTP。V7 原曲响度 −16.82 LUFS，固定增益 −11.18 dB，目标底乐 −28 LUFS。

## D 张紧轮 MEDIA_VERIFIED

以 Gates DriveAlign 静态台架表现偏置摆臂、移动轮轴、让开与回到带背。相机从固定支点跟到移动轴心，检查布光展示铸造臂及加工过的轮缘，接触提示在第 261 帧按求值位置绑定。独立动画、关系核证、剪辑时间轴与声音通过默认入口合成。

样片 output/belt-tensioner/皮带张紧轮怎么让开-视觉V3-preview-1.mp4 长 12 秒，SHA-256 为 e52b8e64abbdbc6d07332b948b72274f25997242551d91da24fb23537ce6c1d1，实测响度 −17.09 iLUFS，解码峰值 0.678。统一摄影、语音、时间轴、缓存和复看可复用；摆臂、可见运动、观察点及证据需单集核实。内部张力、阻尼和实车动态为 UNKNOWN。 [张紧轮研究](../../productions/belt-tensioner/research.md)

## 回归及独立验收

全库共 663 项，655 项通过，8 项按既有用例条件跳过。使用 16 GiB 工作区额度，另用 2 GiB 隔离跑两项预算保护。音乐实验 4 项、Remotion TypeScript 和 Git 空白检查通过。TT-02R 实际导入回放读到合法的 2,924 三角面网格，约 38 × 10 × 17 mm。Blueprint 实测入口另用张紧轮两句验证，其正式引擎、句缓存和样本核验记录在 output/visual-expression-v3/blueprint/receipt.json。

用户本轮额外截图、逐镜指导和修复提示均为零。技术数据、编码抽帧及实际脚轮和张紧轮求值已观察。完整连续观看与听审、主观声线及受众反馈为 UNKNOWN。独立感知验收为 USER_REVIEW_REQUIRED。

## 高清交付 MEDIA_VERIFIED

最终候选为 output/swivel-caster/推车掉头为什么轮子先拐一下-视觉V3-candidate.mp4，SHA-256 为 1c5f338c57efe4fcb0e42111f7f63e6bc46d3c79e3292f80654c26e187cf10c0。1920×1080、30 fps，共 2,109 帧、70.300 秒，AAC 48 kHz 双声道。全片完整解码，核证记录中无机械 FAIL。独立呈现与感知验收仍待用户复核。

最终预演为 output/swivel-caster/推车掉头为什么轮子先拐一下-视觉V3-preview-7.mp4，SHA-256 为 b67d332f03089b512a98410830a7389fd176e03a8953c86f300fa803c755455c。384×216 手机预演为 work/swivel-caster/episode/preview/推车掉头为什么轮子先拐一下-视觉V3-preview-7-b67d332f03089b51-phone.mp4。两路和高清均完整解码。高清与预演的 14 句原始 PCM 哈希、采样区间及字幕完全一致，AAC 包与生成的固定增益混音一致。最终 −17.14 iLUFS、−2.81 dBTP。V7 使用登记区间 [1017120, 2419244] 和 5760 个样本交叉淡化，消除整段直接循环的低电平连接。音效仍绑定原机械回转。 [V7 权利](../junge-theme-v7-rights.md)

Producer 再次观察发现场景中上方长偏心、下方短偏心与早期口播相反，改正标签并重配对应一句。该次更改 13 句缓存命中，只重算 compare-2，33.52 秒推理得到 2.680 秒有效语音。最终高清调度复用 14 句、七个原生动作镜头，时间轴放置 2.34 秒。14 句合计有效语音 46.525 秒。51.6、53.27 和 56.5 秒的编码抽帧用投影确认上长下短和短偏心先摆正。另复查产品、双滚道、胎面接触及回转，保存五张媒体原尺寸图。

M3 七段原生 EEVEE Standard 32 渲染累计 2,863.93 秒，约 47.73 分钟或 1.36 秒/帧。一次渲染中 Blender RSS 采样为 526,048 KiB，Blender 全程峰值和 GPU 总占用 UNKNOWN。实测 TT-02R STL 在隔离目录从原字节首次导入，再完整核对缓存。首次总耗时 424.648 秒，包含共享 Blender 锁等待。缓存重放小于 1 ms，三角面、尺寸及清单一致。

最终解码总凭证为 output/visual-expression-v3/media-verification.json，逐项绑定 A/B、配音、混音、综合片段、跨题材、全片、手机版和 1080p 抽帧。全库八个跳过项涉及本机 Remotion 浏览器、历史生产输出、可选 Blender 见证、冻结样式输入及旧单集本地素材。具体用例和理由在 output/visual-expression-v3/python-delivery.log。新片与验证样片未在平台投放。
