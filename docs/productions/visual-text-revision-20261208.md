# 正式成片画面文字修订

本轮基于 `33b52bac62b21bcbae691aec02443635710e55e5`，复查八音盒和自行车尾部反光片全部十二镜的字幕、叠加文字及原画面。两片的「示意」来自人工填写的 `edit.json` `shots[].labels`。`edit_props` 将它们转换成带时间区间的 `annotations`，`compose_ffmpeg` 用 Pillow 生成透明文字图，再由 FFmpeg 叠入成片。旁白字幕来自实测语音对应的 `cues`。核对两集的 Blender 场景脚本及剪辑配置后，六处已知文字均可追溯到剪辑叠加层。 [八音盒剪辑配置](../../productions/music-box-cylinder/edit.json) · [反光片剪辑配置](../../productions/bike-corner-reflector/edit.json) · [画面文字与合成代码](../../mechanical_video_next/episode.py#L573)

原制作契约要求「教学构建标明示意」和「用画面标明教学模型和定性量的边界」，Director 的对照片方要求「在画面标明原理示意」。这些要求促成了默认加角标。制作契约现已把相关条件和来源留在内部证据，遇到可能的实质误解时向观众交代具体边界。Director 和 Blueprint 在动稿上判断文字的作用，video-review 和 audience-review 在现有审核中按实际画面和时码复查理解、误读和沉浸。 [制作契约](../production-contract.md#内容设计) · [Director](../../.agents/skills/director/SKILL.md) · [video-review](../../.agents/skills/video-review/SKILL.md) · [audience-review](../../.agents/skills/audience-review/SKILL.md)

Remotion 另有自动开场标题、`fullframe_caption` 和 `scienceLabel`，旧版 `legacy` 非全画幅模板还会自动显示镜号和「教学装配 · 原理示意 · 非接触/受力仿真」。`natural_science` 已有独立旧术语的过滤和核查。两片走 FFmpeg，手填角标绕过这条 Remotion 路径。旧版模板及其历史账本的兼容行为保留，本轮在现有视觉设计和评审环节按语境判断观众需要读的文字。 [Remotion 模板](../../remotion/src/index.tsx) · [既有文字处理](../../remotion/src/TextOverlay.tsx) · [旧账本生产入口](../../scripts/produce.py)

## 画面取舍

| 成片 | 取舍与依据 |
| --- | --- |
| 八音盒 | 撤去片头的「木盒全景」、长短齿镜头里与旁白重复的说明，以及展开谱、风叶镜头的制作性标题。保留展开谱的读线、点阵和旋转对应关系。拨齿特写写明「钢齿振幅已放大」，结尾保留找两个同时响的音的观察提示。 |
| 自行车尾部反光片 | 撤去两处车尾亮度角标、阵列放大标题和旁白已讲的回光方向。同灯换件条件、器件名和三次反射顺序帮助观众追踪比较。进入简化光路时写「只看三个反射面」，束宽特写写「光束宽度未实测」。 |

八音盒的真实受力接触仍缺物理求解，反光片实际亮度和束宽仍为定性表达。反光片夜路及同灯换件镜头用亮暗表达现象，配合位置和输入条件，画面上没有数值读数。模型范围、光路推导和机械局限保留在各集研究、Treatment、时间轴和机械证据中。 [八音盒研究](../../productions/music-box-cylinder/research.md) · [反光片研究](../../productions/bike-corner-reflector/research.md)

## 正式入口

```sh
uv run --no-sync python -m mechanical_video_next produce --episode productions/music-box-cylinder --edit edit.json --work-dir work/music-box-cylinder/episode
uv run --no-sync python -m mechanical_video_next produce --episode productions/bike-corner-reflector --edit edit.json --work-dir work/bike-corner-reflector/episode
```

首轮预演时，角标变更影响了镜头签名，两个新版签名集合均缺机械证据绑定，入口各触发一次 Blender 预检，均停在 Metal 初始化。核对逐镜差异仅在叠加层后，为两集各五个受影响镜头追加新版签名和对应的既有关系证据，原版绑定继续保留。两集使用新的输出名，原候选片保留在原路径。 [八音盒机械计划](../../productions/music-box-cylinder/mechanics-plan.json) · [反光片机械计划](../../productions/bike-corner-reflector/mechanics-plan.json)

## 成片和前后对照

两条修订版均为 1920×1080、30 fps、H.264，音轨为 48 kHz 双声道 AAC。对照左边为原版，右边为修订版。有声对照和候选 MP4 保存在本地 `output/`。

| 成片 | 原版与修订版 | 实际编码画面对照 |
| --- | --- | --- |
| 八音盒，76.33 秒，2290 帧 | [原版](../../output/music-box-cylinder/music-box-cylinder-candidate.mp4) · [修订版](../../output/music-box-cylinder/music-box-cylinder-text-revision-candidate.mp4) | [静帧](evidence/visual-text-revision-20261208/music-box-cylinder-before-after.jpg) · [全片有声](../../output/visual-text-revision-20261208/music-box-cylinder-before-after.mp4) · [切点](../../output/visual-text-revision-20261208/music-box-cylinder-cut-points.jpg) |
| 自行车尾部反光片，74.63 秒，2239 帧 | [原版](../../output/bike-corner-reflector/bike-corner-reflector-candidate.mp4) · [修订版](../../output/bike-corner-reflector/bike-corner-reflector-text-revision-candidate.mp4) | [静帧](evidence/visual-text-revision-20261208/bike-corner-reflector-before-after.jpg) · [全片有声](../../output/visual-text-revision-20261208/bike-corner-reflector-before-after.mp4) · [切点](../../output/visual-text-revision-20261208/bike-corner-reflector-cut-points.jpg) |

| 成片 | 原版 SHA-256 | 修订版 SHA-256 |
| --- | --- | --- |
| 八音盒 | `170c0ebbbaad51757a6277cc9ec12243da5bb04071b377cc352f7142e74dc233` | `890e4451819d6c9bf538ac7231e2fe21fc3d60f3e558ede7d85fc083c98ec65d` |
| 自行车尾部反光片 | `af701677e03284a6bcc54356af62f44d38fbe12850c5d1080b3340c337e22437` | `75d2e9f0329e29c58a4e7dfd7b8abd67eb0b0e2e888bddbb648fd45405e3aadd` |

## 复查

- 两片正式 MP4 均完成全片解码，编码画面和技术检查通过。复查全部十二镜的改字区间、手机尺寸抽样和十个切点两侧的编码帧。八音盒约 36.50 秒处，原字幕短暂覆盖展开谱读线的一部分，随后仍可辨认读线与点阵。本轮沿用原字幕。
- 两集各六个镜头的源画面哈希和运动求值一致，两次成功生产均使用既有 Blender 缓存。每集六段 CosyVoice 3.0 均命中缓存，沿用 V7 配乐。AAC 包、解码 PCM、SRT、音画时间戳和切点与原版一致，只重新合成了剪辑输出。 [八音盒验证](../../output/visual-text-revision-20261208/music-box-cylinder-verification.json) · [反光片验证](../../output/visual-text-revision-20261208/bike-corner-reflector-verification.json)
- 连续原速观看、主观听审、独立验收和实际观众反馈仍为 `UNKNOWN`。机械报告沿用已记录的求解及定性表达边界。
- 剪辑测试 11 项和审核相关测试 58 项通过。全量测试运行 672 项，跳过 8 项，其中 12 项触及共享 `work/` 默认 2 GiB 限额。仅为重跑进程设置 12 GiB 限额后，受影响的两个测试模块共 17 项通过。 [全量日志](../../output/visual-text-revision-20261208/tests.log) · [重跑日志](../../output/visual-text-revision-20261208/budget-test-rerun.log)
