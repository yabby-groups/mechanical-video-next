# 偏光墨镜一转，屏幕上的字去哪了？

2026-12-11 · 原创三维科普 · 86.433 秒 · 1920×1080 · 30 fps

- [1080p 候选成片](../../output/polarized-lcd/偏光墨镜一转，屏幕上的字去哪了-candidate.mp4) · [同版全程有声预演](../../output/polarized-lcd/review/full-audiovisual-preview.mp4)
- [完整文案](../../productions/polarized-lcd/narration.txt) · [字幕 SRT](../../output/polarized-lcd/偏光墨镜一转，屏幕上的字去哪了-candidate.srt) · [制作回执](../../output/polarized-lcd/偏光墨镜一转，屏幕上的字去哪了-candidate.mechanics.json)

## 选题与实际参考

由 `produce --next-topic` 选定偏光镜与液晶屏。手机换屏、仪表维修和驾车镜片实测都出现了这个读数问题。本片固定屏幕，让人看见一转即暗、转回即亮，再从光的振动方向讲到同一副眼镜为什么能削弱水面眩光。 [正式选题回执](../../productions/polarized-lcd/selection.json) · [市场、账号与原理依据](../../productions/polarized-lcd/research.md) · [创作 Treatment](../../productions/polarized-lcd/treatment.md)

补看了两条公开参考片每隔约 7 秒的画面及画内字幕。驾车实测用同一片挡风玻璃反光作参照，约 21–42 秒标示不同镜片效果，后段展示产品。仪表维修从卷边入手，约 90 秒展示重新贴膜后的读数，结尾回到装回后的仪表。观察覆盖间隔抽帧，连续声画为 UNKNOWN。驾车实测约 2.9 万播，核查时作者 776 粉丝。投稿时粉丝数、抖音同题需求与题材关注转化为 UNKNOWN。参考片未用于新片画面。 [驾车实测](https://www.bilibili.com/video/BV1cx4y1J7cM/) · [仪表维修](https://www.bilibili.com/video/BV1z3HLz2EcE/)

开放选题使用带有本题条目和光学分类的临时选题台账，`--offline-discovery --as-of 2026-12-11` 载入已另行采集的公开研究及账号证据。生产从 `produce --episode productions/polarized-lcd --work-dir work/polarized-lcd/episode` 进入。 [账号证据](../../productions/polarized-lcd/account-evidence.json) · [配音设计](../../productions/polarized-lcd/voice_direction.json) · [联合时间轴](../../productions/polarized-lcd/timeline.json)

## 成片检查

候选与同版 720p 预演的音视频均通过全长解码。候选为 2,593 帧，AAC 48 kHz 双声道，综合响度 −16.5 LUFS、真峰值 −2.8 dBTP。六段旁白使用 Fun-CosyVoice3-0.5B-2512 实配并按联合时间轴混入频道 V7。末句约在 85.61 秒结束，读数回到亮处，音乐尾音留到出点。候选 SHA-256 为 `2ff41e2949732e0f99df85a5f2b4499b0a6afc627344a6ec8c60d9c9bc8f380f`，同版预演 SHA-256 为 `b2cbed29f1cb97f24f1071d1ae3b5913b3c17247b43982d2c95beecc76582190`。

复看 1／5／9 秒的同屏亮、暗、复亮，21 秒的横向电场与传播轴，37 秒的液晶剥层，46.8／52 秒的斜向投影与正交近灭，55／56.5 秒的铅笔投影及字幕位置。早版铅笔和字幕重叠，候选已把铅笔移到亮度面板上方。59／65／70 秒对照同一片水底石头与水面亮纹，73／76／80／85.7 秒复查仪表回归。仪表、光路和水面是定性原创教学模型。逐镜采样的光学与动画关系六镜 PASS。制作回执的整体机械呈现、原速连续观看、主观听审、独立验收与观众理解为 UNKNOWN。

图文稿围绕挑选偏光墨镜时怎样检查常用仪表，配图取候选片同一仪表的明暗状态。成片与图文均处于候选阶段。

## 2026-12-12 画质优化

- 00:00–00:12 和 01:12–01:26 的仪表和镜框使用较柔和的高光，读数仍随镜片旋转熄灭、复亮。
- 00:12–00:27 的蓝色波形和电场箭头与灰白色传播轴拉开色差。00:27–00:41 以冷灰、蓝绿和琥珀色区分液晶层和两片偏光片。
- 00:41–00:58 的蓝色入射电场和橙色透射分量在重合处都留有可见轮廓，辅助圆线降低亮度。
- 00:58–01:12 延伸河床去掉画面顶部黑边，压低背景固定高光并平滑石头轮廓。按原动画逐步减弱的白色反光仍可用来对照同一片河床。

六镜沿用原姿态时间和镜头边界。Eevee 渲染采样从 4 提到 12，以无损 PNG 进入合成，完成字幕后输出 H.264。场景和合成入口见 [画质场景脚本](../../productions/polarized-lcd/scene_quality.py) 和 [合成脚本](../../productions/polarized-lcd/finish_quality.py)。

优化版为 1920×1080、30 fps、2,593 帧、86.433 秒，音视频均通过全长解码。五个切点对应第 349、824、1221、1747、2172 帧（从 0 起算）。原 AAC 的 4,053 个包与优化版逐包同哈希、同时间戳，SRT 字节一致。抽查成片 44 帧，覆盖六镜、五个切点前后及亮暗变化、字幕与末帧。原速连续观看和主观听审仍未完成。优化版 SHA-256 为 `d0729c6931435a629c1f74e95e4a5e954a6ca629c2bff0f0d4e5469c142929b0`。

[1080p 画质优化版](../../output/polarized-lcd/偏光墨镜一转，屏幕上的字去哪了-画质优化-1080p.mp4) · [前后对照](../../output/polarized-lcd/偏光墨镜-画质前后对照.jpg) · [字幕 SRT](../../output/polarized-lcd/偏光墨镜一转，屏幕上的字去哪了-画质优化-1080p.srt)

## 发布记录

2026-12-12，用户确认本片已发布。具体平台、作品链接与实际使用的封面版本待核。
