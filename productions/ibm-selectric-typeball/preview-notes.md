# IBM Selectric II 核心动作预演

[有声预演 MP4](../../output/ibm-selectric-typeball/selectric-ii-core-preview.mp4) · [可编辑 Blender 场景](../../output/ibm-selectric-typeball/archived-versions/30a5df32075e/selectric-ii-core.blend) · [完整旁白](narration.txt) · [创作研究](research.md)

| 时间 | 画面与声音 |
| --- | --- |
| 0:00–0:03.60 | 同一个 A 键按两次，两声击打分别对应纸上出现一个双层正体 `a` 和一个单层斜体 `a`。匹配剪辑略过换球，保留两枚字同框。 |
| 0:03.60–0:06.00 | 拉回 IBM Selectric II 外观，移开外壳进入机内。先看一遍原速量级的击打。 |
| 0:06.00–0:11.70 | 金色标记跟随球上的小写 `a`。镜头沿字球移动，从上方看转与倾，再切近色带侧面看贴合和回退。慢放击打在 0:09.77。 |
| 0:11.70–0:15.80 | 固定侧镜，以滚筒与齿条为参照看字车向右一格，随后回到原速量级与同一行纸字。 |

有田兄的换球演示让观众反复回到纸面确认结果，本片把两次结果压到同一行、同一机位。景深鲤鱼用铅芯把外观和剖面接起来，本片用小写 `a` 延续视线，从按键和凸字追到印迹。机壳、字球、字形动画及机械拟音均为本集制作。配音采用 CosyVoice 3.0 频道音色，使用 V7 配乐。 [有田兄原片](https://www.bilibili.com/video/BV17p4y1j7Ck/) · [外部样本与观察记录](research.md)

## 资料与建模范围

- IBM 维修手册 Form 15-1（1972）以印刷页 23–24 的定位与字车支承图、29–32 的倾斜和旋转选择、39–40 的进字说明为参照，并比对了实机换球与内部机构演示。实际机器由不同传动控制球的转角和倾角，打印时色带位于字面与纸张之间。进字时棘爪先让开，字车在发条拉力下向右一步。本预演做到球座、带色带的接触与复位、齿条参照和字车位移。内部选字连杆和棘爪动作留待详细制作。 [IBM 维修手册](https://bitsavers.trailing-edge.com/pdf/ibm/typewriter/selectric/S241-5615-1_Selectric_7X1_7X3_7C5_8X2_8X5_Service_Manual_1972.pdf) · [实机内部](https://www.bilibili.com/video/BV1Jg4y1y77k/)
- 用户手册印刷页 3 和 23 对应换字球及 12 CPI 的 Courier 12、Courier 12 Italic。字形依据公开字样重绘，预演放大了纸面以便辨认。美国版 88 字布局交叉核对了打印项目的字位表和 Dave Hayden 的 `charmap88`。两颗球的小写 `a` 位于从上数第三带，模型旋转坐标为小写半球的 `−2` 列。 [用户手册](https://site.xavier.edu/polt/typewriters/IBMSelectricII.pdf) · [正体字样](https://www.selectric.org/selectric/fonts/courier12.gif) · [斜体字样](https://www.selectric.org/selectric/fonts/courier12italic.gif) · [88 字布局及打印项目](https://github.com/settinger/selectric_typeballs) · [Dave Hayden 字位表](https://selectricrescue.org/balls/SelectricElement88.scad)
- 固定机位的步距按 12 CPI 取约 2.12 mm。标为「原速」的 30 fps 段按约 65 ms 的打印周期量级制作。慢放给出动作先后与接触关系，凸轮相位、局部形状及运动曲线采用预演近似。

## 文件复现

场景和混音由本集的两个脚本生成。已配置频道语音和 V7 音源的项目环境可从根目录执行以下命令。Blender 使用项目现有的串行制作锁。

```sh
episode=productions/ibm-selectric-typeball
preview_work=work/ibm-selectric-typeball
PYTHONPATH=. uv run python -c '
from pathlib import Path
import subprocess
import sys
from mechanical_video_next.workflow import lock

with lock(Path("work/production.lock"), wait=True):
    subprocess.run(sys.argv[1:], check=True)
' /Applications/Blender.app/Contents/MacOS/Blender --background --python "$episode/preview_scene.py" -- \
  --frames "$preview_work/final-preview-frames" --blend "$preview_work/selectric-ii-core.blend"
PYTHONPATH=. uv run python "$episode/assemble_preview.py" \
  "$preview_work/final-preview-frames" "$preview_work" "$preview_work/selectric-ii-core-preview.mp4"
```

交付文件为 960 × 540、30 fps、474 帧，时长 15.8 秒，含 48 kHz 双声道 AAC。已完整解码并用成品抽帧核对开场、选字、击打、回程、进字和结尾。混音峰值约 −3.5 dBFS，听感待预演确认。

MP4 SHA-256 `11c7835e8bc55f510941e9e10ef2fc6878424336da15afdce4cc5e2bb0386b7f`
