# IBM Selectric II 发布记录

用户确认了 [运镜修正版有声动稿](../../output/ibm-selectric-typeball/selectric-ii-workprint-motion-fix.mp4)，据此进入正式渲染。保留 [原动稿](../../output/ibm-selectric-typeball/selectric-ii-workprint.mp4) 供对照，其 SHA-256 为 `e477682e244079990dd8a276e889256bc8d0e0e090e18edf54c20a1f3af05727`。用户复看原版时指出跳帧。全片逐帧的容器时间戳连续，镜头内部有 388 次重复取源帧和 62 次跨过一张源帧。

## 运镜与转场修复

- 约 1.83 和 5.33 秒，两次直接从 A 键按下切到纸上的字样。开场换球的两段使用对应机位交接，扣柄和字球仍按原导向运动。
- 从约 13.25 秒开始，镜头从金色小写 a 所在的字球顺着机身移到 A 键。15 秒接入键下视角的位置和构图已对齐。
- 约 47.50 秒明确标出常速示意回放。约 49.29 秒以字球退回、字车尚未前进的状态接进字镜头，纸上的印迹维持在原位。
- 运动镜头用三维场景按剪辑时刻采样，包括源帧之间的动作。纸面读字的静止镜头和可用的原始帧直接使用缓存。原剪辑总时长 70.75 秒，原 CosyVoice 3.0、V7 和机械拟音混音原样复用。

修正版为 960×540、24 fps，共 1,698 帧。Blender 渲染约 11 分 03 秒，新渲染 1,592 帧，复用 106 个输出位置的画面。修正版 SHA-256 为 `ee9d7219ddc6f9b9301fe254f5bb921f843f1e8dcf5b2b98fcab1cad9f079b41`。

修正版动稿 MP4 的完整视音频解码通过，逐帧视频时间戳等间隔，AAC 音频流与原版逐字节一致。已从修正版 MP4 抽帧核对开场闪切、字球到 A 键、击打到进字的接缝。

复现时使用与 [原有动稿](workprint-notes.md#复现) 相同的 Blender 和串行锁。为 `workprint_scene.py` 传入 `--motion-fix --frames work/ibm-selectric-typeball/workprint/motion-fix/frames`。合成时在原命令追加 `--motion-frames work/ibm-selectric-typeball/workprint/motion-fix/frames`，读取已保留的 `mix.m4a` 并单独输出修正版 MP4。

## 正式渲染

[1080p 正式成片](../../output/ibm-selectric-typeball/selectric-ii-final-1080p.mp4)为 1920×1080、30 fps、H.264/AAC，共 2,123 帧，片长 70.77 秒。SHA-256 为 `bee4800996de0d0bd392ba434c1b296df9af497080d71a1d8c5b2930832dbf54`。

保留确认版的镜头顺序、运镜、机械动作和混音。各镜头按相同时间线就近对齐到 30 fps 的输出帧，直接从 Blender 场景求值并渲染 1920×1080。两处静止的纸面各渲染一张原生帧。画面标注按输出分辨率绘制。常速回放保留单帧击打接触。

Blender 渲染 2,042 张原生帧，用时 27 分 58 秒。编码及封装用时约 33 秒。成片完整解码通过，全部视频帧的时间戳等间隔，AAC 音频流与已确认的动稿逐字节一致。抽检了成片的 16 个时点，覆盖整机与字球、字体对照、字球至 A 键的运镜、慢放与常速击打、复位进字及结尾。成片在当前环境的正常速度连续观看和试听为 UNKNOWN。

正式渲染使用同一串行锁，为 `workprint_scene.py` 传入 `--final --frames work/ibm-selectric-typeball/workprint/final-1080p/frames`。合成时将 `--motion-frames` 指向该缓存并追加 `--final`，沿用 `workprint/mix.m4a`。

## 发布资产

封面使用本集同一三维模型的整机和 Courier 字球透明渲染。两版分别排布整机、字球和标题，均保留可辨认的纸卷、键盘和球座。已按长边 320 px 的缩略图检查标题及产品轮廓。 [3:4 竖版 1080×1440](../../output/ibm-selectric-typeball/selectric-ii-cover-3x4.jpg) · [4:3 横版 1440×1080](../../output/ibm-selectric-typeball/selectric-ii-cover-4x3.jpg) · [微信视频号、抖音、小红书文案](release-copy.md)

## 作品和运营证据

- [外部研究](research.md)记录了同题爆款、同账号普通样本及三维机械样本。[动稿说明](workprint-notes.md)将观察对应到开场同键换球、约 7.5 秒开始跟踪小写 `a`、约 44 秒色带击打以及后段进字。可以用这些时点读留存曲线，并用观众对换字体、选字或进字的主动复述检验理解。
- 12 月 19 日晚已在抖音、小红书和微信视频号发布。三端发布时间及首轮后台数据见 [12 月 20 日三平台复盘](../../docs/plans/operations-growth-review-20261220.md)。各平台实际上传版的 SHA-256 和所用封面版本待核实。
- 沿用现有[发布后复盘](../../docs/douyin-post-review.md)。抖音优先对照同龄作品的 2 秒跳出、5 秒留存、完播和归因关注，保留各平台实际可得的指标。发布后的播放与互动只能说明对应包装、版本和流量条件下的表现。若只有汇总数据，开场对照和中段设计的效果仍待验证。
