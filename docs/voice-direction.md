# 正式中文配音

Episode 和 Blueprint 共用 `directed_narration.measure_production`。新片使用 `config/voice-profile.json` 的 CosyVoice 3.0 频道声音及 PCM 处理配置。逐镜旧剪辑也使用同一 CosyVoice worker。历史 Neil WAV、配置和核证可读取，重新输出时先按 CosyVoice 实测长度修改时间安排。历史的 `config/narration-default.json` 绑定原 Neil 试听批准凭证，供存档核验。

## 模型与频道音色

正式配置选用 Fun-CosyVoice3-0.5B-2512、CPU 和上游 `inference_instruct2`，以原台词、逐句语速和受控表达指令生成配音，参考录音提供声音条件。通过模型文件及 Python 环境身份绑定实际推理。原模型以 24 kHz 合成，特征测量后按正式混音配置处理成 48 kHz、16 bit 单声道 PCM。合成使用同一项目原创文案的普通话男声 eSpeak NG 合成参考，使用形态合成，未使用真人录音。媒体候选的发音、气质和自然度由实际听审确认。

已有模型位于 `.voice-data/models/cosyvoice3`。默认 Python 3.11 环境是 `.voice-data/runtime/cosy-runtime`，COSY 源码固定于 `074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc`。本机 PyTorch 2.3.1、Torchaudio 2.3.1、ONNX Runtime 1.18.0。模型路径及缓存可使用 `MECHANICAL_VOICE_MODELS` 和 `MECHANICAL_VOICE_CACHE`。在支持 Metal 的 Apple Silicon 上，可为配音测量和正式导出同时设置 `MECHANICAL_VOICE_DEVICE=mps`。语言模型通过 Apple GPU 解码，声学模型和采样留在 CPU。录音缓存区分设备，切换设备或录音版本后需重新核对字幕切点。

```sh
uv run python -m scripts.prepare_voice_reference
uv run python -m mechanical_video_next produce --episode productions/swivel-caster
```

参考脚本使用 eSpeak NG 1.51，并验证输出 SHA-256。上游模型发布页的元数据声明 Apache 2.0。源程序、模型、公开示例素材及实际参考分别记录。 [模型发布页](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512) · [eSpeak NG 合成原理](https://github.com/espeak-ng/espeak-ng)

## 逐句导演与时间轴

在现有 Treatment 中写每段观看目的和叙述意图。用好奇起问、用动作揭示和因果解释组织文案，把换气及停顿交给自然语义。写 `beats` 为重要动作指定语气、词语和语速。补充 `action_anchors` 时按机械动作帧及原文短语写入。正式配音保留原生语速，用断句和语音槽安排停顿。自然陈述、好奇、惊讶、解释和回味都有受控提示，随台词送入 CosyVoice 的 `inference_instruct2`。回执记录实际指令，具体语气仍由试听判定。自由表演备注、重音、情绪强度及读音覆盖仍记录为未映射控制。旧版固定提示可以复现已绑定的录音。同句试听需检查提示有没有被读出，并核对实际表达。处理阶段维持 1 倍速度。字幕切换点根据实际录音标定。没有可验证的结构化拼音映射的覆盖项会记入回执。用分句、文字和可听改写解决读音或时长问题。

```sh
uv run python -m mechanical_video_next.directed_narration plan joint-plan.json beats.json voice_direction.json
uv run python -m mechanical_video_next.directed_narration render joint-plan.json voice_direction.json output/voice-audition
```

Episode 的 `voice_direction` 写本集配置相对路径。Blueprint 脚本可提供 `voice_direction` 或 `voice_beats`。默认无分集配置时，入口使用同一频道声音与通用讲解方向。语句按实测样本数落位，字幕共享样本时钟。句子超过硬边界时保留已封存语句，Producer 调整该句内容或独立槽位后继续。相同句的缓存不受切点或观测字段变化影响。模型、参考、实际推理控制及 PCM 处理纳入句级身份。单模型进程在一批语句之间复用，第一句记录初始化耗时。发生错误时结束本次组装并保留诊断。

正式入口按每条录音的 PCM 样本数和低电平区间记录节奏。长句内停顿、异常首尾静音及纯汉字语句的显著快慢会留在回执。带缩写或数字写法的台词仍检查时长和静音，字速应结合实际读法判断。有效时长以低于 −38 dBFS 且持续至少 100 ms 的区间估算。新录音出现明显异常时，同一声线和请求语速最多自然重录一次，只有改善且能落入原有时间槽的候选才会自动采用。已绑定字幕的录音和可复用的整集回执保留原 PCM。语速筛查和自动选配之后，仍要在原速下复核连贯性、语气和发音。

导演试听可用 `--prior` 复用录音。只改一个声音时使用 `--segment ID --prior PATH`，或在该句加 `take` 重抽。实际 MP4 绑定最终 AAC、话语源 PCM、实际时码和字幕。试听可选运行 `directed_narration qa --sensevoice CONFIG` 定位转写差异。听审用于确定发音、语气及表达效果。

收到整片语速或听感问题时，先从已有 PCM 取一段能听到设问、解释和发现的旁白，沿用本集音色与原文。按需要对照原声、局部调速和留白、短语重录。将模型语速和试听剪辑变速分开记录，留存实测时长和句间隔，再根据实际试听确定需要重录的段落。定稿合成后在原速下核对重点词与机械动作，并听旁白、拟音和配乐是否相互干扰。 [咖啡机短试听](plans/drip-coffee-quality-audit-20261217.md#配音链路和真实试听样本)

历史配音对照可使用 `compare --engine neil --engine cosyvoice3`，第一路从存档读取已有 PCM。 [历史评测](voice-direction-evaluation.md)
