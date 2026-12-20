# 热端视觉训练 V2 候选

本次是原创教学模型，不对应指定产品；保留上一级目录的 V1 场景、源码和成片。最终 20 秒候选、两张画面对照见 `output/hotend-visual-study/v2/`。画面对照选相近观察对象，并非同一时刻或同一镜头。参考片素材仅出现在本地对照图中。

## 可复用制作源

- `scene_v2.py`：基于 V1 的 Blender 场景，包含驱动轮、惰轮、丝材、切开的半管、热区示踪、散热片及风扇、移动平台、逐渐生成的打印线、三台相机和灯光材质。
- [hotend-study-v2.blend](../../../output/hotend-visual-study/v2/hotend-study-v2.blend)：上述模型与动画的 Blender 保存文件。丝材带状标记用于展示运动，不是真实表面特征；橙色上升圆环是热迁移示意。
- `narrate.py`：原文案和 CosyVoice 3 合成入口；`voice/` 保存本次实际使用的四句 PCM。`finish_v2.py` 含原创合成电机与风扇音效、V7 配乐、编码和比较图制作方法。V7 权利记录见 `assets/audio/metadata/junge-theme-v7.json`。
- 帧率 24，480 帧；以 `work/production.lock` 串行执行 Blender。`scene_v2.py --out DIR --preview` 为 640×360、每三帧动稿；去掉 `--preview` 为 1080p 每帧渲染。通过本地 `run_v2.py` 启动，例如 `UV_CACHE_DIR=/private/tmp/hotend-uv-cache uv run python productions/hotend-visual-study/v2/run_v2.py --out work/hotend-visual-study/v2-final-r3`。合成使用 `UV_CACHE_DIR=/private/tmp/hotend-uv-cache uv run python productions/hotend-visual-study/v2/finish_v2.py`。

## 科学范围及来源

Prusa Research 官方知识库《Extrusion stopped mid-print (Heat creep)》说明热端加热块上方过热、热断上部过热时丝材可能在热端内较高位置软化并堵塞，送料轮可能磨削丝材；该文也说明热蠕变只是堵塞的可能原因之一： https://help.prusa3d.com/article/extrusion-stopped-mid-print-heat-creep_1948 。该场景是概念演示，不是热传导、材料流动、接触力或风场仿真，也不表示所有热端或故障都这样发生。风扇与散热片的出现是教学拆装，不是打印过程中实际装配。

## 局限与检查

- 从 V1 的 640×360 抽帧与 V2 两轮预演抽帧发现并修正：惰轮轴摆转；平台与丝线静止不关联；散热片缩放弹出；热端外部球状变形的误导。最终候选须以导出的实际成片复查。
- 驱动轮齿尖几何和理想无滑动速度用于演示，不是实际滚花齿与丝材变形的接触求解；惰轮力学、弹簧、压力及失步没有建模。早软化用局部鼓起表示，没有真实材料流动或堵塞过程。热传播环和颜色为符号示意，散热效果没有量化。固液界面及喷嘴内部形状仍简陋，平台挤出线与竖丝的接头只是圆柱交叠；产品外壳和制造细节、镜头变化与参考仍有明显差距。
- V2 是学习候选，不是经过观众验证的成片。参考及输出的连续正常速度观看与感知听审未完成；抽帧、编码检查和音频波形存在不能替代实际视听。独立观众理解未知。
- 最终候选以 FFmpeg 完整解码无报错：1920×1080、24 fps、20 秒，含 H.264 视频与 AAC 音频。抽查画面及两张比较图；音频平均电平 -17.6 dB、峰值 -0.5 dB（采样峰值）。这些技术检查不等于听审。候选 SHA-256：`aea739b8822b5b7cbad84b3820c1986eee81c73bf93e63488b35499a3efd4c65`。
