# MV-011 抽拉龙头怎么还差一截？

2026-12-31。主创 gpt-6.3-astra high、研究 gpt-6-luna medium、独立审片 gpt-6.3-astra high，均核过本机回执。第二条全新作品，未发布。

- 先看喷头停住、瓶子移开和软管回弯两段动稿。手动再拉起、移瓶、放回。限位配重与瓶嘴的接触平面相同，瓶身让开软管。底部弯曲半径不变时，最低点移动量是喷头的二分之一。
- CosyVoice 3.0、junge-mandarin-v1、channel-continuous-v1。首句满幅由系统恢复，实听后第 1、4 段另录。原第 8 段有齿音及音色变化，另录后尾字仍不清，删去过渡问句。其余沿用。SenseVoiceSmall 辅助校时，分段听核，画面按实录调整尾镜。原 V7 叠接，软管摩擦、碰瓶嘴、喷头归位的接触声按动作定位。
- 预演 2d1dcbdd954a8f59297e17086c98f49a0c1c181e63651b3fd48470de5884f7ce。24 帧抽查，1.8 秒见原因，约 5.28 秒归位。抬起后再挪开，35.7–37.4 秒加箭头看瓶嘴。正式导出补全柜内固定侧上端接管的弯曲走向，避免误读为第二根独立管。
- 成片 2b24340e5c89237b40357a87a49d0c3127d67958077e8ee92b4862fc72188d5e。16 帧复查，含 13–19 秒接管、两尺和尾句。预演与正式 AAC 各按 0、16、32、48 秒至出点分段原速下混听完，尾句完整，V7 未压字。两张封面缩览。全解码无报错，未检出连续黑帧，1861 帧，−16.4 LUFS，峰 −2.9 dB。连续音画合看及人工验收 UNKNOWN。[独审](independent.md)
- 重现使用正式旁白、混音、SRT 和 timing.h，无需重复合成。仓库根执行 bash productions/pullout-counterweight/render.sh 1920 0 1861 picture，确认 work/pullout-counterweight/fonts 有系统 STHeiti Medium.ttc 链接，执行 bash productions/pullout-counterweight/finish.sh picture ../../work/pullout-counterweight/check.mp4。covers.py 从干净画面 1.82 秒取景。
