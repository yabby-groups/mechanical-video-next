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
