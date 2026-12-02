# 音乐驱动机械动画实验

DT Swiss 350 MTB 36 SL 使用原有 Blender 模型和棘齿几何校验，新增一套按最终 WAV 时间编排的拆装和运转镜头。可复用部分包括音乐分析、乐段拼接、事件编译和编码核对。型号专用的场景与镜头编排放在 `scene.py` 和 `score.py`。原厂资料和模型适用范围见 [研究记录](../../productions/dt350-freehub/research.md)。

## 复现

从仓库根目录运行。使用 Python 环境中的 NumPy 和 SciPy、系统 FFmpeg，以及能从本机登录会话访问 Metal 的 Blender。现有渲染器和制作锁会串行运行预演和高清任务。示例的输出目录可改为新的目录以保留每轮结果。

```sh
export PYTHONPATH=.
export UV_CACHE_DIR=work/uv-cache
experiment=experiments/music-driven-mechanical
destination=output/experiments/music-driven-mechanical
source_mp3=/Users/lmj/Downloads/w1__db0273709866_mp3.mp3

uv run --no-sync python "$experiment/music.py" "$source_mp3" "$destination" --edit "$experiment/music-edit.json"
uv run --no-sync python "$experiment/score.py" "$destination/score.json"
uv run --no-sync python "$experiment/direction.py" "$destination/beat-map.json" "$destination/score.json" "$destination/visual-timeline.json"
uv run --no-sync python "$experiment/render.py" "$destination" --tier preview --width 480 --samples 3
uv run --no-sync python "$experiment/encode.py" "$destination" preview
uv run --no-sync python "$experiment/review.py" "$destination" preview
```

复看实际动稿并修复问题后进入高清渲染。相同参数可以续跑已写入的帧。改动场景或画质时，使用新的输出目录，或者移动已有缓存再重渲。局部修复可用 `--range START END` 选择半开帧区间，或用 `--frames` 指定零基帧号。

```sh
uv run --no-sync python "$experiment/render.py" "$destination" --tier final --width 1920 --samples 16
uv run --no-sync python "$experiment/encode.py" "$destination" final
uv run --no-sync python "$experiment/review.py" "$destination" final
uv run --no-sync python "$experiment/encode.py" "$destination" highlight --frames 1046 1622
```

换曲时先运行音乐分析，按实测瞬态和乐句选择源网格、循环边界与结尾。听辨乐句与音色衔接仍需要实际听审。配置中的 `expansion` 支持定义整轨、局部或高潮循环区间，传入 `--target-seconds` 可按目标时长生成段落计划，保留整段循环和源文件的结尾。带时间戳的乐段区间、相位和拍号由本次曲目实测与编排决定。新曲的镜头脚本应按新 Beat Map 编写。

## 成片卡点复查

```sh
uv run --no-sync python "$experiment/final_beat_audit.py" FILM.mp4 FINAL_MUSIC.wav TIMELINE.json AUDIT.json
uv run --no-sync python "$experiment/final_beat_audit.py" REVISED.mp4 FINAL_MUSIC.wav REVISED_TIMELINE.json AUDIT_V2.json \
  --baseline-audit AUDIT.json
uv run --no-sync python -m unittest discover -s "$experiment" -p test_final_beat_audit.py
```

时间轴使用零基 `frame`、`fps` 与 `events`。每个事件包含 `type`、`object` 和 `music_time`。工具先扫描 MP4 全部解码帧的空间结构变化、运动配准、亮度和邻帧对照，再与计划匹配。音频优先使用 MP4 解码后的 PCM。参考 WAV 用于比较峰值检测差异和波形相关。强音和节拍相位由多频段谱通量、低频节律及其相干性判断。四拍重音相位与能量转折是推断；无稳定周期时保留分拍未知。光流复杂、叠化、遮挡或同机位跳剪需按疑似点复核。

`--landmarks` 可提供绑定 `media_sha256` 的 JSON。每个 `observations` 条目按事件对象名索引，包含实际解码帧检查得出的闭区间 `frame_interval`，并可附证据和备注。卡点报告使用观察所得区间及实际音频峰值给出偏差，没有可辨画面证据时保留 UNKNOWN。
