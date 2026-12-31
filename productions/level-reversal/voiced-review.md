# MV-012 水平尺摔过，还能不能信？

2026-12-31，主创 gpt-6.3-astra high、研究 gpt-6-luna medium、独审 gpt-6.3-astra high，均核对原生回执。未发布。

0–8 秒动稿检查调头及接触，约 1.5 秒气泡稳定居中，6.02 秒同位置调头后偏右。首句和第 9 段重录解决第一次的呼吸声和读音问题。沿用 CosyVoice 3.0 连贯段落及 V7，实录校对 SenseVoiceSmall，按实际接触时刻加落尺声，桌面清洁及做记号有短摩擦声。三维刚体运动以同一底面为参照，未模拟实际跌落。各镜黄色端标跟随同一端。第一段先让气泡移动到平衡点。

预演 f5e308d43d6b528660dd958ebb2411f1c7a17b021078405e838dc320fda115da。主创 26 帧手机预览。独审提示 50.72 秒参照易误读，改为相对尺底的高低。尾段另做局部动稿后改为左右同框，分别从气泡管中心画偏移量，撤掉两次无对应动作的拟音。

成片 808e141f47b814cdcb57408eb1db66386ed7ff326d615766769d0fcf33e5478d，16 帧复查开头、说明和并列对照，缩小查封面。预演与正式版均按 0/16/32/48/64 秒至尾分段原速听完单声道，末句完整，前景可辨。全片解码 2309 帧，未检出黑帧，−16.4 LUFS，峰 −3.3 dB。正常速度连续合看和人工验收 UNKNOWN。[独审](independent.md)

复现优先复用正式 WAV、字幕和 timing.h。根目录 bash productions/level-reversal/render.sh 1920 0 2309 picture，work/level-reversal/fonts 内保留系统 STHeiti Medium.ttc 链接，bash productions/level-reversal/finish.sh picture ../../work/level-reversal/check.mp4。covers.py 取 7.24 秒。
