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
