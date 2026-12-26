# 暖气片机械温控阀 · 拟音

拉合窗帘和阀口微距使用贴近动作的短声。冷房间里，阀门全开时旋钮转动依旧只配手轮摩擦，保留水流稳态。阀瓣开始造成可见的节流变化时，才随剖面使用水流渐弱或渐强。这里的流声是动画的提示，响度由画面节奏决定，实物响度和流量未经录音测量。

| 48 kHz 单声道 PCM | 长度 | 峰值 / RMS | 对应动作 |
| --- | ---: | ---: | --- |
| `knob-turn.wav` | 21 帧 | −21.4 / −35.3 dBFS | 手轮开始转动。细小塑料摩擦由带限噪声生成 |
| `flow-down-cc0.wav` | 38 帧 | −23.7 / −41.9 dBFS | 近镜阀瓣移向阀座，流声逐步收小 |
| `flow-up-cc0.wav` | 38 帧 | −23.7 / −40.7 dBFS | 同一机位见到阀瓣离座，流声恢复 |
| `curtain-draw-cc0.wav` | 33 帧 | −19.6 / −33.6 dBFS | 窗帘开始滑动，布料和帘轨一起移动 |

## 来源和恢复

手轮、织物和流声的合成层使用固定种子的带限噪声和动作包络，没有外部采样。实录层截取两份 2026 年 12 月 26 日核见许可的 CC0 音效，均为原发布页公开的高质量 MP3 预览。帘轨片段减速，频带收窄，平滑冲击峰后叠在织物声上。管内水流片段作近景底层，缩小频带并按画面调整起落。机器型号、材质和水压没有与录音条件配对。

| 原录音 | 作者及描述 | 许可和下载出处 |
| --- | --- | --- |
| Curtain Rail Draw Fast.wav | Frozentape。卧室内将帘轨上的窗帘从打开拉到闭合，使用 sE Electronics X1，原录音未经处理。截取第一遍拉动 | [录音及许可](https://freesound.org/people/Frozentape/sounds/547838/) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) · [MP3](https://cdn.freesound.org/previews/547/547838_7362022-hq.mp3) |
| Ambiance_Water_Pipe_Short_Loop_Stereo.wav | Nox_Sound。近距离录制管内水流循环。两种水流变化共用这份声源 | [录音及许可](https://freesound.org/people/Nox_Sound/sounds/648946/) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) · [MP3](https://cdn.freesound.org/previews/648/648946_9250976-hq.mp3) |

可从仓根目录复现。如需恢复实录层，把两份 MP3 存到 `work/thermostatic-radiator-valve/foley/source/`，前后文件名称和 SHA-256 如下。运行过程中会校验原件，按 FFmpeg 9.0.2 的当前本地解释生成 WAV。不同 FFmpeg 版本重新生成后，使用新素材的 SHA-256 重新绑定时间轴。

| 本地源文件 | SHA-256 |
| --- | --- |
| `freesound-547838-hq.mp3` | `e65e613b461a61dc9cb1594284f61203b0bdc120f27d30da783196318cee853f` |
| `freesound-648946-hq.mp3` | `b6efa1982924ead5ee444047b86d352508d4eef326bc3212e300efd5ca30acf9` |

```sh
mkdir -p work/thermostatic-radiator-valve/foley/source
curl -L --fail https://cdn.freesound.org/previews/547/547838_7362022-hq.mp3 \
  -o work/thermostatic-radiator-valve/foley/source/freesound-547838-hq.mp3
curl -L --fail https://cdn.freesound.org/previews/648/648946_9250976-hq.mp3 \
  -o work/thermostatic-radiator-valve/foley/source/freesound-648946-hq.mp3
uv run python productions/thermostatic-radiator-valve/foley.py --recorded
```

省略 `--recorded` 可离线制作四条纯合成 WAV。输出在 `work/thermostatic-radiator-valve/foley/`，命令报告每个包络的帧数、峰值、RMS 和素材 SHA-256。连续动作需要另一时长时，按实际 30 fps 画面用 `--knob-frames`、`--flow-frames`、`--curtain-frames` 调整。

## 联合时间轴

把拟音放在实际动作开始帧，末帧按样本长度写为半开区间。活跃镜头须能看到该动作，并提供对应 `review.*` 通道。下例用二值运动通道，它在试例的第 901 帧从 0 变为 1。实际填写本集样本见证的通道、镜头及绝对帧。水流对应 `contact` 或 `release`，窗帘对应 `slide`。有绑定 `sample` 时，`kind` 为事件类别，原生混音器按绑定 WAV 合成。

```json
{
  "sounds": [
    {
      "id": "knob-turn-warm",
      "action_id": "contrast",
      "kind": "slide",
      "event": "手轮在原有刻度环上开始转动",
      "start_frame": 901,
      "end_frame": 922,
      "sample": {
        "path": "work/thermostatic-radiator-valve/foley/knob-turn.wav",
        "sha256": "66595eacd55e3391f0fc201d439cbebed2b6425639b8ff42ece75a68105d0d2f"
      },
      "witness": {
        "channel": "review.foley.knob_moving",
        "previous_range": [0, 0],
        "range": [1, 1]
      }
    }
  ]
}
```

已校验素材 PCM 参数、帧数、峰值和 SHA-256。独立串联样本 `work/thermostatic-radiator-valve/foley/audition.wav` 保留原出声电平，按手轮、水流变小、水流恢复、窗帘的顺序拼接。主会话实听这段 5.383 秒的样本，确认帘布滑动和水流变化可辨。语音可懂度及同步以实际有声预演和成片为准。
