# 正式中文配音

Episode 和 Blueprint 共用 `directed_narration.measure_production`。联合时间轴提交完整原创旁白、各段关联的知识点和可发声区间。创作者按照知识深度、讲解逻辑和观众体验决定篇幅和结构。正式入口直接合成、检查、输出 PCM 和实录字幕时间轴。

```sh
uv run python -m mechanical_video_next produce --episode productions/tt02-gear-pair
```

## 频道配置

`config/voice-profile.json` 固定 Fun-CosyVoice3-0.5B-2512、CPU、上游 `inference_instruct2`、单条中文讲解提示和原生速度。参考使用已登记的 eSpeak NG 1.51 普通话合成音，绑定 SHA-256。CosyVoice 源码版本为 `074ca6dc9e80a2f424f1f74b48bdd7d3fea531cc`，项目本机使用 Python 3.11、PyTorch 2.3.1、Torchaudio 2.3.1 和 ONNX Runtime 1.18.0。运行时对实际代码、环境、权重、参考和处理配置记录身份。模型以 24 kHz 合成，按现有处理配置裁去开头和末尾的多余静音、规范响度、输出 48 kHz 单声道 PCM。模型和处理速度均为 1.0。 [模型发布页](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512) · [eSpeak NG 合成原理](https://github.com/espeak-ng/espeak-ng)

本地资源沿用 `.voice-data`。模型在 `models/cosyvoice3`，默认运行环境在 `runtime/cosy-runtime`，检测复用 `runtime/sensevoice-onnx` 和 `models/sensevoice-small-onnx`。参考可用 `uv run python -m scripts.prepare_voice_reference` 核验和重建。正式链路使用内置文本前端，数字、单位和型号读法在合成副本内转换，字幕仍保留原文。模型配置和参考按已有资源管理约定保存。

## 连续讲解与实测时间轴

相邻且属于同一知识点的语音槽合并，模型在同一次请求内表达设问、发现和解释的承接。按知识点与剪辑里的明显留白保留段落边界。语音槽和镜头独立，原生节奏可以跨切点。字幕版面可按标点拆条，使用 SenseVoiceSmall 标记的实录时间定位。

基于音频和转写检测漏读、附加或重复内容、指令串读、异常静音、明显持续快慢和音色偏移。明确异常时换固定恢复种子，最多重录该段一次。失败报出段落及原因。相同文本、推理与声音条件的已封存 PCM 可复用，只有剪辑时点变化时可用旧 PCM 重新定位。给超过原语音槽的完整实录留出所需剪辑时间。

存档中绑定 PCM 的字幕、逐镜旧工程和显式历史导演命令保留供复现和维修。Episode 的 `voice_direction` 和 Blueprint 的 `voice_direction`、`voice_beats` 继续显式调用逐句方案。逐句方案启用 `direct_performance` 时，陈述和惊讶分别转为中文提示送入模型。重音和情绪强度缺少直接控制，提示的表达效果需实听。旧版按句回执可用 `directed_narration render --prior` 复用，亦可用 `--segment` 局部修复。常规新片使用上面的正式入口。 [历史评测](voice-direction-evaluation.md)

## 听感回归

模型、参考、文本处理、推理、音频处理或语音时间轴逻辑变化时，使用同一套配置重听游标卡尺的小数推导、洗衣机偏载设问与因果解释、IBM 字球型号及原理、遥控车末段完整讲解。样本采用历史旁白原文。听完整语义的承接、原生快慢、发音及画面配合。自动指标用于定位明确异常。频道基线的真人讲解感以集中试听确认，日常制作直接使用验收后的配置。

2026-12-20 对照使用遥控车齿轮稿第 8–10 句，固定模型、参考、CPU、每句种子和 1× 速度，重放 `0b9f56c`、`2c0f46e8`、`19efaee` 的语音请求和推理。旧版处理后三句分别为约 4.07、2.49、4.12 秒，后两版均为 4.90、3.47、3.70 秒。时长差异已出现在干声。按旧起点重建剪辑时，后两句因避免语音重叠分别顺延约 0.50、0.30 秒。这组文案在后两版请求相同，主要对照定位到 12 月 15 日一起修改的提示与推理路径。连续候选还恢复同段上下文，复用原模型和参考。历史发行片和可找到的旁白干声用于核对停顿和时长范围，发行字幕间隔只表示剪辑时序。持续速度、静音和音色阈值是异常筛查，听感仍以集中试听确认。

回归稿范围以各集的 `narration.txt` 行号为准。游标卡尺用 7–8、10–11、13–14 行，洗衣机偏载用 1–6 行，IBM 字球用 1–3、5–7 行的非空行。遥控车用完整 21 句，复听时可着重第 8–10 句的互质解释与第 17–21 句的传动取舍。
