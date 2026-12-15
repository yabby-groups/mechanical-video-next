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

新建单集直接使用 `produce --episode`。正式入口在 Blender 开始出图时应用场景画质。原生镜头正式渲染默认 Standard 32，沿用作者选择的 EEVEE 或 Cycles 和 AgX。预演使用 Draft 6。真实片段显示收益时，可选 Premium 64 或 Hero 128。正式 FFmpeg 源片用 CRF 14，合成用 CRF 15。历史剪辑可沿用原生场景。已有的 `visual_pipeline: 2` 继续由 `configure(scene)` 设置画质。Workbench 可用于预演，正式技术示意可以在具体镜头上选择 `render_quality: technical`。正式片段复用时核对实际渲染器、色彩变换及片段哈希。Remotion 图解继续用既有渲染器。

原生场景可直接用 `cinematic.surface`、`finish`、`area` 和 `studio_world` 构建材质与布光。用 `observation_path` 复用透视镜头、缓动和逐帧锚点，也可以直接调用 `product_visuals.observe`。配置驱动场景可在已有 `camera_path` 中选择跟踪部件或 `camera_rig`。本次旋风分离器的透视跟拍、剖视与定性流线见 [V2 场景](../productions/cyclone-dust-separator/v2/scene.py)。

`blender/cinematic.py` 提供按材料族选择的 PBR 表面、可复位的对象级材质槽替换、仅参与渲染的倒角、矩形面积灯和跟踪目标相机。材质族由型号证据和镜头用途决定。表面尺度用 `mm_per_unit` 与局部毫米方向传入。未知材质用 `illustrative=True`，技术高亮留给材质槽或已有图解。关键接触、孔轴配合和装配缝的真实尺度保留在受证据约束的模型中。

用 `blender/product_visuals.py` 将实物照片可辨的轮廓和横截面写成放样站点。确认模型焦距及手机上的辨识度后再细化近处的轮廓、翻边、销端与接缝。表面替换件保留父级和机械来源，对接触有影响的几何依实际模型核验。按产品选择布景和材料，握套、暖色木柜、装配金属分别在实际片里判断。将用到的共享几何脚本登记在 `scene_inputs`。

让切点或连续运镜共享一个可定位的观察对象，例如铰杯、钉芯轴线或阀帽密封缘。透视相机可用 `observe` 指定该点在手机画幅上的位置。机位随接触关系移动或换到能看到新关系的方向。分离件应沿资料支持的路径移动。对交叠遮挡较多的外壳可以使用已有 `science_scene.opacity_tracks` 逐步打开观察面，沿用其材质副本和透明度动画。

产品外观和使用场景默认用透视取景。先用机位、距离和前后遮挡建立尺度，再选焦距保留产品形状。结构观察可用长焦弱透视或正交。接口近景在闭合装配中先确定配合轴、真开孔、止口与密封面，剖视沿用同一轮廓和壁厚。软管两端的路径切向与插接轴一致。

在同一动作中更换机位时，两段可以取同一 Blender 源片的不同帧区间，或取共享动作绑定的各机位源片。沿联合时间轴填写 `actions`、`action_views` 和 `source_start_frame`。保持实际播放速度，按真实动作时点安排画面和拟音。成片的机械报告提供切点前一帧与后一帧的零基索引和共用动作 ID。正常动稿同时生成切点前后原速 MP4，窗口及输出帧范围绑定预演的 SHA-256。用解码画面核对共同部件、遮挡、前后关系和方向。确认有问题时修复源场景并复查相邻切点。独立声音和视觉审查记录实际覆盖。

GESIPA NTX 单集在 36 秒用同源时钟从握柄全景直接切到盲侧微距。在相同机位范围拨近鼻嘴和钉芯，增大盲侧鼓包的画面占比。片尾同一构图容纳两种板厚。三组历史题材 A/B 和制作成本见实证报告。 [实证报告](productions/visual-quality-upgrade-20261201.md)
