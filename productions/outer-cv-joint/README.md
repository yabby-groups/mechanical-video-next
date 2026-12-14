# 车轮拐着弯，半轴怎么传动力？

从前轮转向时的轮端接头切到十字轴台架，再沿外球笼的钢球看传力路径和等速几何。场景采用教学尺寸。橙弧示意外滚道的位置，三维求值覆盖实际画面中的轴端相位、球心位置和台架对照运动。真实滚道接触、球自转和受力分配待验证。 [研究依据](research.md) · [画面安排](treatment.md) · [配音全文](narration.txt)

以下命令在仓库根目录执行。使用项目现有 Blender、FFmpeg、CosyVoice 3.0 频道配置和 V7 曲目。正式渲染和预演共用生产锁。

```sh
# 按已提交的镜头和时间轴预演全片，预演选择每五帧的一帧。
uv run python -m mechanical_video_next produce \
  --episode productions/outer-cv-joint \
  --work-dir work/outer-cv-joint/episode \
  --preview-shots 8

# 改动配音文案后重新合成和测量 17 句，再重建联合时间轴。
PYTHONPATH=. uv run python productions/outer-cv-joint/measure.py
PYTHONPATH=. uv run python productions/outer-cv-joint/build_edit.py

# 正式输出 1920×1080、30 fps，复用匹配的逐镜缓存。
uv run python -m mechanical_video_next produce \
  --episode productions/outer-cv-joint \
  --work-dir work/outer-cv-joint/episode
```

`scene.py` 是八镜的 Blender 源码。`build_edit.py` 从逐句样本数和镜头参数生成剪辑、联合时间轴、语音导演及机械核验索引。`mechanics_review.py` 由正式入口调用，独立读取 Blender 求值结果。输出目录为 `output/outer-cv-joint/`，机械呈现待复查时，正式入口导出 `-candidate.mp4` 及配套字幕和核验收据。

[本次候选片核验](review.md)记录成片哈希、实际抽帧时码、音轨检查和待复看项。
