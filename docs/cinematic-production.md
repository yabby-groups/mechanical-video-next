# 电影化三维制作

从一处必须看懂的动作设计镜头。安装外观用能看出使用位置和材质的机位。说明性拆解保留至少一个装配参照，从轴向拔出到侧向分离都有明确的用途。观察弹簧、齿面或密封时，可以近看接触，随后回到包括输入和结果的画面。能用固定相机比较状态时，把运动留给机械。

## 现有 Blender 入口

普通 Blueprint 镜头可在已绑定的基础镜头设置 `visual_profile: cinematic-native-v1`。将取景写在已有的 `science.camera_path`、`camera_rig` 或正交取景字段。导演在已有 `studio_lighting` 可调整主光、补光、轮廓光、环境颜色和强度。基础镜头可用同一字段配置 `engine`、`render_samples`、`lights`、`material_overrides` 和 `preserve_materials`。灯的位置、目标与面积以装配最大包络边长除以四为尺度，功率按面积同样缩放。材质覆盖按对象精确匹配。场景背景和可见的地面由布景负责。

| 方案 | 使用方式 |
| --- | --- |
| Workbench | 省略 visual_profile。快速核对几何、视野和运动。 |
| 旧棚拍 | 保留 `printer-ep03-studio-v1` 及其原参数。 |
| EEVEE | 新 profile 的默认发动机。面积光、AgX 与已有 PBR 材质。 |
| Cycles | 在新 profile 选 `engine: CYCLES`。从同构图抽帧确认具体收益与成本。 |
| 原生场景 | 可直接以 `blender/cinematic.py` 的相机、面积光和 shader 函数组合源 Blend。保持原动作和呈现动画各自可检查。用现有分块渲染、音画时钟和 QA。 |

片场材质以原资产为依据。可用拉丝纹理区分金属表面，用粗糙度变化描绘涂层或塑胶，用木纹提供安装情境。保留读懂形状和接触所需的明暗分离。微距镜头先确认上、下游零件各在何处，再决定景深是否会遮掉关键线索。

## 复现门把手样片

以项目根为工作目录，先确保已拥有门把手 `restored-3d/revised` 的实际 Blend、原始帧、专利和 Neil 文件。下面的 Blender 二进制使用本机安装。执行清单和可用本地源见 [实证报告](productions/cinematic-3d-20261122.md)。

```sh
task=output/tasks/door-handle-return-20261121
blender_bin=/Applications/Blender.app/Contents/MacOS/Blender
"$blender_bin" -b "$task/restored-3d/revised/door-handle-return.blend" --python-exit-code 1 \
  --python examples/door-handle-return/cinematic_scene.py -- "$task/cinematic/reproduction" \
  --width 960 --samples 12 --core --revised
PYTHONPATH=. uv run python examples/door-handle-return/cinematic_edit.py \
  core "$task/cinematic/reproduction"
```

`--full` 渲染整个 1215 帧；加 `--revised` 使用约一秒的弹簧座微距。`--motion-patch` 只生成半开源帧 [556, 794) 的局部替换段。对应的 `full --revised` 合成命令需要 `animatic/native-picture.mp4` 作基线，生成逐区间拼接记录。完整预演共用同一段实测 Neil WAV，并保留原创拟音配方和混音检查。相同输入用原配方和同一输出目录可恢复分块；修改素材或镜头时使用新的输出目录，以保留上轮记录。

[镜头库](../config/cinematic-shots.json) 保存技术状态和真实媒体。采样审查用于发现确定的问题，持续的镜头价值由精确 MP4 连续审查确定。并行核对机械资料与画面时，保留各自证据。旧实验的 B/C 记录仍在，引用的 MP4 缺失时，从证据可用的镜头着手。

## 两个题材的复用范围

门把手用了门、饰盖及两次机位关系的定制编排。皂液泵使用相同摄影和材质代码，调整焦距和目标以容纳完整回升。泵的透明边界、活塞、钢球与弹簧仍来自原生源场景。环境、取景、读懂因果所需的部件和装配遮挡由每个题材决定。科学范围和版权继续走原项目验证。

## 单集制作

新建的场景使用 `produce --episode`。在 edit 中用 `"visual_pipeline": 2` 固定本集采用的视觉版本。历史 edit 省略该字段时沿用原脚本和编码设置。场景在设定尺寸、完成机械求值并准备输出后调用 `blender/episode_quality.py` 的 `configure(scene)`。共享入口记录实际 Blender 引擎、采样值、色彩管理和 JPEG 设置。预演用 Draft 6，常规正式镜头用 Standard 32。只有真实样片显示收益时，通过镜头的 `render_quality` 选择 Premium 64 或 Hero 128。单集正式 FFmpeg 源片用 CRF 14，合成用 CRF 15。Remotion 图解继续用现有渲染器。

`blender/cinematic.py` 提供按材料族选择的 PBR 表面、可复位的对象级材质槽替换、仅参与渲染的倒角、矩形面积灯和跟踪目标相机。材质族由型号证据和镜头用途决定。表面尺度用 `mm_per_unit` 与局部毫米方向传入。未知材质用 `illustrative=True`，技术高亮留给材质槽或已有图解。关键接触、孔轴配合和装配缝的真实尺度保留在受证据约束的模型中。

在同一动作中更换机位时，两段可以取同一 Blender 源片的不同帧区间，或取共享动作绑定的各机位源片。沿联合时间轴填写 `actions`、`action_views` 和 `source_start_frame`。保持实际播放速度，按真实动作时点安排画面和拟音。成片的机械报告提供切点前一帧与后一帧的零基索引和共用动作 ID。用解码画面检查构图和辨认线索，用已有机械报告检查动作状态。独立声音和视觉审查记录实际覆盖。

GESIPA NTX 单集在 36 秒用同源时钟从握柄全景直接切到盲侧微距。在相同机位范围拨近鼻嘴和钉芯，增大盲侧鼓包的画面占比。片尾同一构图容纳两种板厚。三组历史题材 A/B 和制作成本见实证报告。 [实证报告](productions/visual-quality-upgrade-20261201.md)
