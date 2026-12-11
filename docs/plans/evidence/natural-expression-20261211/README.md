# 电梯对重与糖衣结晶有声 A/B

| 样本 | A 文案 / B 文案 | A / B 成片与干声 |
| --- | --- | --- |
| 电梯对重，44.733 秒 | [A 全稿](elevator-counterweight/A.txt) · [B 裁段稿](elevator-counterweight/B.txt) | [A 成片](../../../../output/natural-expression-study-20261211/elevator-counterweight/A.mp4) · [B 成片](../../../../output/natural-expression-study-20261211/elevator-counterweight/B.mp4) · [A 干声](../../../../output/natural-expression-study-20261211/elevator-counterweight/A-voice.wav) · [B 干声](../../../../output/natural-expression-study-20261211/elevator-counterweight/B-voice.wav) |
| 糖衣结晶，46.267 秒 | [A 全稿](candy-glass/A.txt) · [B 裁段稿](candy-glass/B.txt) | [A 成片](../../../../output/natural-expression-study-20261211/candy-glass/A.mp4) · [B 成片](../../../../output/natural-expression-study-20261211/candy-glass/B.mp4) · [A 干声](../../../../output/natural-expression-study-20261211/candy-glass/A-voice.wav) · [B 干声](../../../../output/natural-expression-study-20261211/candy-glass/B-voice.wav) |

原素材、音轨和成片对应本地工作区中的 `output/` 与 `work/`。媒体指纹可用于复核本轮测试版本。连续观看和主观听感未采集，画面抽样与音轨时点用于复核编排。 [抽样帧](ab-frames.jpg) · [媒体指纹](media-verification.json)

## 复现编排

1. A 从 `picture-binding.json` 关联的正式候选起点截取对应帧数，在原制作目录的 `narration.wav` 裁取同样时长。A 画面重编码为 H.264，保留原烧录字幕，原混音重编码为 AAC。
2. B 从原联合时间轴截取相同区间并替换为对应 `B.txt`。糖衣首段从第 40 帧开始。使用项目 CosyVoice 3.0 `instruct2` 实配，速度首句 1.02、其后 1.04。向首段提供好奇、后续提供解释的语气指示。具体语音 SHA、48 kHz 上的起止样本和字幕偏移见两份 `B-voice.json`。
3. 从原镜头缓存按 `picture-binding.json` 对应镜头哈希和原构图取画。沿用原动作、镜次和截点，用实配时长确定新字幕，混入 V7 与落在区间内的原拟音。V7 SHA-256 为 `5c2eb17207674638be801fb2e5b4afb7e0220592cf54419f038d69ff7228bfa1`。
4. 复验四条 MP4 的完整解码可用 `ffmpeg -v error -xerror -i <片段> -f null -`。帧数、编码与媒体 SHA 见同目录探测记录。现场听感和连续观看另记。
