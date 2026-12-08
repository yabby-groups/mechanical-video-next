# 火车过弯为什么能用同一根车轴

在弯道上，两条钢轨路程不同，却共同承托一对固定在同一根轴上的轮子。用暖、冷两条路径显示两轮转过同样角度时各自走多远，再把横移和紧弯时的踏面限制带回整车。轮轨和客车采用通用教学几何，踏面锥度与曲线尺度放大。零件、轨道、曲线、材料和运动由本集 Blender 脚本生成。 [文案](narration.txt) · [研究](research.md) · [Treatment](treatment.md) · [RISSB 实际轮轨讨论，印刷页 14](https://www.ariso.org.au/wp-content/uploads/2019/03/GL_Wheel-and-Rail-Profile-Development_Final.pdf)

本集目录保留可复现的公开研究依据和选题决定。正式运行的内部运营证据由本地档案保存。实验已导入现有经验库。 [发现记录](discovery-receipt.json) · [账号决定](account-evidence.json) · [增长实验](operations-experiment.json)

## 复现

已有剪辑可以从正式入口生成全长动态预演，再按实际预演哈希提供带时码的检查。全长使用 CosyVoice 3.0 实测语音和 V7 底乐。画面由 Blender 逐镜渲染，FFmpeg 合成。第三方参考画面、音频和脚本均未用于片中。

```sh
uv run python -m mechanical_video_next produce --episode productions/rail-wheelset --work-dir work/rail-wheelset/episode
```

修改文案时先生成并实测配音，再重建时间轴。若沿用已选题材，下面的 Blueprint 默认复用本集保存的账号决定。

```sh
uv run python -m productions.rail-wheelset.blueprint --audition
uv run python -m mechanical_video_next.directed_narration render work/rail-wheelset/voice/plan.json work/rail-wheelset/voice/direction.json work/rail-wheelset/voice/audition
uv run python -m productions.rail-wheelset.blueprint
```

[低成本两视角对照](../../output/rail-wheelset/core-visual-comparison.mp4) · [完整有声预演](../../output/rail-wheelset/火车过弯为什么能用同一根车轴-preview-7.mp4) · [实际预演复查](preview-review.json)

## 实际候选与复查

69.4 秒，1920 × 1080、30 fps、H.264 / AAC 48 kHz。候选 SHA-256 为 `f28682795fd53c7c7bd255e66cca8bb5e89d773cfa47ce7b5eae6c310dde0235`。技术与编码图像检查通过，共 2,082 帧、4,157 个机械求值姿态。7 句 CosyVoice 3.0 的语音身份和 V7 配乐绑定均已核。 [候选 MP4](../../output/rail-wheelset/火车过弯为什么能用同一根车轴-candidate.mp4) · [字幕](../../output/rail-wheelset/火车过弯为什么能用同一根车轴-candidate.srt) · [完整机械回执](../../output/rail-wheelset/火车过弯为什么能用同一根车轴-candidate.mechanics.json)

从候选抽检全长 16 个时点。0:01 识别车窗、双轨和行驶方向。0:05–0:17 看共轴和轨道长度，后段外侧轮接近画框下沿。0:24 看到同一踏面上的两道对应滚动圆。0:30–0:37 轮对横移，接触位置仍需色带和旁白辅助。0:40–0:45 两条距离色带从同处增长。0:50–0:55 的紧弯支持定性解释，样本中未见轮缘贴靠，不作轮缘接触实证。1:00–1:08 能读到轮对的位置变化和最后停留。连续观看、主观听审、独立验收和平台效果 UNKNOWN。正式入口保留候选状态，机械呈现总状态 UNKNOWN。

本地渲染保留正式选题回执的原始引用。提交版时间轴使用仓库相对路径和公开研究依据。脚本已确认计划、声画时序与其它创作内容一致，并重新通过单集输入校验。实际候选与首次渲染时的时间轴仍由本地发现记录哈希绑定。
