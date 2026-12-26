# G01《舐犊之爱》V2 制作记录

本目录为独立 V2 审阅件，不覆盖 V1，不发布。旁白版本已由用户明确确认，完整内容及确认记录见 [narration.txt](narration.txt) 和 [narration-approval.json](narration-approval.json)。

## 已完成

- 历史整段配音：[narration-v2.mp3](output/narration-v2.mp3) 已生成，FFprobe 实测 50.616 秒、MP3、24 kHz、单声道且完整解码正常；用户后来明确选择逐句 audiogen，因此此整段音频保留但不用于当前 V2。
- 逐句配音：按 `qwen3-tts-flash` / `Ethan` 分 15 个原文句段生成。第 1 句及第 4–15 句成功进入 audio-cache，共 13 段，实际缓存音频时长合计 42.336 秒；第 2、3 句未生成。每段状态、缓存路径及实测时长见 [audio-sentence-status.json](audio-sentence-status.json)。
- 图片：`gpt-image-2.5-ext` 批次生成五张故事线稿，原图 2048x2048，保留在 [assets](assets/)。依用户要求建立 2048x1152 的 16:9 居中裁切工作图，位于 [assets/working](assets/working/)。实际查看了五张工作图，母子、浅沟和右侧嫩草可辨；角色斑纹有变化。
- 制作参数与场景映射保存在 [whiteboard-task.json](whiteboard-task.json)，生成提示词保存在 [image-prompts.jsonl](image-prompts.jsonl)。

## 阻塞与失败

- 转写：此前对历史整段音频按 `--srt --language zh` 请求 `gpt-4o-transcribe-diarize`，初次请求和一次恢复请求均返回 `HTTP 500; check authentication and model availability`。两次均未生成 transcript `.txt`、`.json`、`.srt`。新的逐句配音缺少第 2、3 段，未拼接，也没有对其发起转写；旧录音的失败转写不能替代新录音时间轴。
- 逐句 audiogen：第 2 句和第 3 句分别返回 `HTTP 503`。每个请求无自动重试；成功的其他句段已缓存并复用，失败句段没有替代音频。
- 失败调用均通过 `uv run python /skill2api/skills/srt-whiteboard-animation/scripts/whiteboard_pipeline.py audio-cache`，其 `--command-json` 指向 `/skill2api/skills/audiogen/scripts/audio_gen.py`；第 2、3 句分别以 `--text-file audio/sentences/02.txt` 和 `--text-file audio/sentences/03.txt` 请求，模型 `qwen3-tts-flash`、音色 `Ethan`。错误均为 `Audio provider request failed: HTTP 503`。
- 封面：同一图片批次前五张成功；第六项生成请求返回 URL，但技能 CLI 下载失败，提示复用原 URL。URL 未被 CLI 写入可恢复日志；未再次生成。独立封面目前缺失。
- 白板绘制、标注预览、低清预览、正式单幕、合成、字幕、抽帧均未运行：逐句音频未完整、没有新配音转写时间轴，且五张图尚无 annotation。相应成果没有创建。转写的最近一次错误命令为 `python3 /skill2api/skills/transcribe/scripts/transcribe.py --file output/narration-v2.mp3 --srt --language zh --out-prefix output/narration-v2-transcript-resume1`，错误为 `Transcription provider request failed: HTTP 500; check authentication and model availability`。逐句配音失败命令与错误记录在音频状态文件中。

## 恢复

需补齐逐句配音第 2、3 段后，按句序拼接并转写新音频；复用 13 段成功缓存、五张图及已确认文案，随后建立字幕、标注及流水线状态。缺失句段需新的明确恢复请求，不能静默重试或用旧整段录音替代。封面仍需要可复用的原返回 URL；图片 CLI 的下载错误没有保留该 URL。所有失败均保留实际错误。
