# MV-010 螺丝进去了，板缝怎么还在？

主创原生回执 gpt-6.3-astra high MATCH，研究 gpt-6-luna medium MATCH，独立审片 gpt-6.3-astra high MATCH。批次 astra-original-20 第 1 条，12 月 31 日制作，未上传。

- 先查 0–7.1 秒动稿，首帧剖面，螺丝下降到 1.63 秒而板缝不变。3.71 秒替换为上板过孔，约 6.83 秒闭合。上板与螺钉同步下移只发生在下板咬合、头部抵住上板后。一圈按实物 2.4 毫米，双尺比较的是相对位移，省略木纤维弹塑性。61.2–69.6 秒复查头部接触与板缝。
- CosyVoice 3.0 原声线，实录分段对齐 SenseVoiceSmall。首版 34.87–55.1 秒音色起伏，“转”近“拽”，“粗”尾音模糊。第 6–8 段改写并用同一配置重录，余段原样保留。全牙、转动、孔径和末句已实听，不照抄识别的“悬压”。V7 原速叠接，合成旋动摩擦、木材接触和着座拟音，依据 cue 与动作曲线排入。
- 768×432 预演 SHA-256 0acb106068471ef394d7b0be2b3f2764526776b48428c2bf70919716272cf3d6。全片抽 28 帧。按独审，12.24–20.90 秒让上下两把尺从同一圈开始，浅色木板改深色标尺。50.89–61.19 秒勾出引孔内壁，随咬合淡出。局部动稿复核标尺和进孔后正式渲染。
- 1080p30 成片 79 秒。主创抽 24 帧，包含两段修订前后切点和尾句，320 像素宽可见两尺及孔壁；封面分别缩览。预演与导出各按 0/16/32/48/64/79 秒分段原速听完 AAC 单声道下混。原声能听清，未听到截尾。全片解码通过，blackdetect 0.033 秒阈值未报黑帧，整片 −16.5 LUFS、峰 −3.4 dB。正常速度连续合看与人工签收 UNKNOWN。[独审](independent.md)
- 从保留的 timing.h、字幕和交付 WAV 复现，先建 work/screw-clearance/fonts 并链接系统 STHeiti Medium.ttc。仓库根执行 bash productions/screw-clearance/render.sh 1920 0 2370 picture，再执行 bash productions/screw-clearance/finish.sh picture ../../work/screw-clearance/check.mp4。covers.py 取该画面第 1.85 秒，保留原有配音缓存，重建声轨无需新推理。
