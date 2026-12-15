# 知识价值驱动的生产入口复查

## 原有行为及本次改动

| 核对位置 | 实际行为与问题 | 本次处理 |
| --- | --- | --- |
| 开放选题从 `workflow.main` 进入 `topic_selection.review`，后台候选交接调用 `product_research.topic_handoff` | 原入口已要求完整原创旁白先于制片，但「值得分享的知识」只是一句原则。结构核证交接首先呈现资产搜索和三维发现，容易把「资料够不够建模」当作研究终点。 | `producer_next` 从观众既有认识起步。真实数据用于发现问题，可靠来源用于追原理、应用或设计解释，允许换角度。资产交接明确放在知识取舍和完整文案之后。 [正式分派](../../mechanical_video_next/workflow.py) · [选题指令](../../mechanical_video_next/topic_selection.py) · [产品交接](../../mechanical_video_next/product_research.py) |
| `workflow.producer_prompt` 由旧账本更新路径写入，包含阶段性的 90–180 秒建议和开场秒点。正式新片从 `workflow.main` 进入 `episode.produce` | 新片的时长已由联合时间轴决定。历史账本仍有对应旧版本的阶段规则。 | 沿用正式 Episode 入口。移除了研究记录偏向三维可用性的提示。保留历史任务原有版本和约束，避免恢复气刹等已有工作时改变行为。此次未增加知识评分、字段、模板或审核角色。 [正式 Episode](../../mechanical_video_next/episode.py) · [历史契约](../history/production-contract-20261124.md) |
| 项目创作纲领、制作契约和 Producer 配置 | `98be247` 已引入知识发现，`93a13d0` 将整篇原创文案和通读放到制作前，并去掉选题推荐时长。调研时检索了当前树及可见 Git 历史，未发现 `MISSION.md`。 | 把理解取舍、现实用途和可迁移的认识写进纲领。正式声画从完成通读的原创稿展开，早期可行性探索按需。现有 GPT-6.2 Sol high 配置用于 Producer。 [创作纲领](../../CREATIVE_MANIFESTO.md) · [制作契约](../production-contract.md) · [Producer 配置](../../.codex/config.toml) |

选题入口交回的是候选证据与创作提示，Producer 在会话中完成研究取舍与写作。项目的机械研究技能负责核证所讲到的产品、装配与动作。正式制作入口再读取本集的独立视觉轨、旁白轨和声音轨，按联合时间轴做渲染与合成。导演、配音和复看技能给会话提供工作指引。CLI 负责读取和执行本集配置，创作决定发生在进入制片前。 [创作技能](../../.agents/skills/mechanical-video/SKILL.md) · [结构核证](../../.agents/skills/mechanical-research/SKILL.md) · [导演](../../.agents/skills/director/SKILL.md) · [配音](../../.agents/skills/voice-director/SKILL.md) · [复看](../../.agents/skills/video-review/SKILL.md) · [联合时间轴读取](../../mechanical_video_next/episode.py#L119)

## 历史作品与运营证据

《自动卷收购物袋》开头较快给出回卷反差，随后进入端盘、卷轴等交代，实际画面取样约 40 秒才进入卷簧储能。抖音约 14.4 小时的五秒留存 47.04%，均播 7.92 秒，完播 1.31%，归因关注为 0。《涡旋压缩机》开头 5–8 秒已给出围住冷媒的画面，约 45 小时抖音 293 播、归因关注为 0。两片无法归为同一个开头问题。游标卡尺给出了观众自己能用的读数步骤，洗衣机脱水把降速和翻衣动作接到同转速下的偏载对照。两者在近一周播放领先，关注效率也有明显差别。作品采样、实际旁白与近龄记录分别提供创作线索和运营结果，现有数据无法把分发表现归因于某一项创作决定。 [八片实际取样](../../productions/water-hammer-arrestor/reference-review.md) · [12 月 15 日双平台运营数据](operations-growth-review-20261215.md)

最近一轮整改已在 85.50 秒的水锤候选中呈现水流方向与压力前沿方向的区别，并用活塞剖面交代用到的空气容积。气刹候选则从失压、储气走到全列制动时差和电控差异。两次已有实际候选和技术复查。历史记录仍缺完整连续视听证据和可归于这些候选的发布后结果。 [水锤制作复查](../../productions/water-hammer-arrestor/reference-review.md) · [气刹修订记录](../../productions/freight-train-air-brake/review.md)

## 本轮验证

`produce --next-topic --offline-discovery --as-of 2026-12-15` 成功供应 12 个候选和改后的 Producer 指令。自动抖音采集不可用，本地旧版 12 月 7 日账号快照含已不兼容的台账项，直接采用 12 月 15 日已入库的双平台复盘和导出。本轮旋风集尘的公开需求证据来自年龄不同的两条木工问答。同题抖音播放、粉丝数和低粉突围量级仍未知。 [选题与研究](../../productions/cyclone-dust-separator/research.md)

联动验证使用 `produce --episode` 为旋风集尘制作一条原创片。从能看见的两根接管追到外涡与内涡、粗细颗粒的不同去向以及后级滤芯，最终交代额外流阻和减轻滤芯负担的取舍。 [完整文案](../../productions/cyclone-dust-separator/narration.txt) · [视觉构思](../../productions/cyclone-dust-separator/treatment.md) · [实际候选复查](../../productions/cyclone-dust-separator/review.md)

发布后用约 24、72、168 小时快照与同平台、相近龄期作品比较。按可得数据记录播放、前段留存、均播、完播、点赞、评论、分享和归因关注。评论查看哪些观众主动复述了原理、纠正了用法或提出后续问题。当前作品尚无发布后数据，长期效果需跨作品观察。
