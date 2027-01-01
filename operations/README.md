# 君哥拆机器运营入口

以本库的「制作下一部视频」启动，每轮先看最新可取得的三平台观测、未闭合问题和与本题相近的案例。账号访问受限时记录尝试及各端最近可用时间，继续选题和制作。

| 长期栏目 | 每轮恢复的资料 |
| --- | --- |
| 爆款研究与选题 | [外部样本按平台作品号去重的出处](research/historical-source-index.json)、[最新研究及采用记录](experience.md)、[正式选题台账](../docs/topics/README.md) |
| 历史作品与创作经验 | [作品及版本登记](works.md)、[逐部复盘](observations/historical-work-reviews.md)、[历史高表现与近作反例](observations/2026-12-23-historical-review.md)、[制作经验](experience.md) |
| 运营数据与持续学习 | [问题台账](issues.md)、[发布索引](observations/historical-release-index.jsonl)、[旧发布回执](observations/historical-publication-receipts.json)、[本轮整合统计与恢复办法](migration.md) |

最新为 [1 月 1 日早间复盘](observations/2027-01-01-080900-morning.md)。抖音和小红书已见轴承发布，保留两端页面快照、约 21 小时的三片对照和昨天的轴承逐秒曲线。视频号仍需登录。[12 月 31 日早间偏心扣](observations/2026-12-31-085328-morning.md) · [12 月 31 日下午首轮轴承数据](observations/2026-12-31-162304-work-rows.json)

[12 月 29 日下午后台采集](observations/2026-12-29-afternoon-capture.md)。已核开口扳手 MV-004 抖音、小红书发布及首轮数据，账号日表截至 12 月 28 日。视频号助手仍在登录页。

[12 月 28 日晚间后台观察](observations/2026-12-28-evening-live-snapshot.json)、18:55 用户提供的后台观察和 [12:51 午间原表](observations/2026-12-28-midday-review.md) 分开使用。[暖气阀首集和续集对照](observations/2026-12-28-radiator-valve-comparison.md) 按实际声画核查首集的同操作对照，以及续集 2–5 秒、10–19 秒掉点与先前已讲过的窗帘知识。[开放选题](research/2026-12-28-open-topic.md) · [MV-003 斜轧穿孔交付与复验](../productions/rotary-tube-piercing/operations.md)

12 月 27 日凌晨历史迁移基线为 69 个有发布证据的题材、157 个机械发布键、95 项历史复盘。 [统计及缺口](observations/historical-audit-counts.json) · [早间分布](observations/2026-12-27-morning-review.md) · [机械表开场复看](observations/2026-12-27.md)

历史迁移基线为 [12 月 23 日抖音和小红书](observations/2026-12-23.md)及 [12 月 22 日视频号](observations/2026-12-22.md)。另已增量追加 [12 月 26 日可取得的账号数据](observations/2026-12-26-account.json)、[作品行](observations/2026-12-26-work-rows.json)、[评论](observations/2026-12-26-comments.json)及[抖音逐秒留存](observations/2026-12-26-retention.csv)，采样时刻和原始文件 SHA-256 见各记录及[来源映射](source-map.json)。视频号助手本次仍停在登录页。针对同一作品继续保留不同观察时间，按实际平台发布键找版本和采样行。`sample` 指向所选快照，`history` 保留源行。历史路径日期、源内统计窗口和采集时间分别使用各字段。

11 月 16–28 日的补充反馈在[缺源回收索引](observations/2026-11-16-to-28-recovered-observations.json)。输入 236 条，199 条经原采样时刻、标题、主要指标和来源 SHA-256 核对后链接到既有归档，另 37 条增量保留。对应 4 个原始导出文件当前均不在工作区，记录保留其仓库相对路径和原记 SHA-256，并标明无法重新校验。

## 日常数据更新

| 平台 | 账号入口 | 本集与近期作品 |
| --- | --- | --- |
| 抖音 | 创作者中心 → 数据中心 → 账号运营 → 作品数据、粉丝数据，导出原表并记表内起止日 | 内容管理 → 作品详情，保留单篇表。记录作品号、发布时间、2 秒跳出、归因关注、推荐占比和可见逐秒曲线 |
| 小红书 | 创作服务平台 → 数据看板 → 账号数据，分别保存观看及粉丝趋势 | 笔记数据 → 导出数据，必要时进入笔记详情，取封面点击率、平均观看、退出及归因关注 |
| 微信视频号 | 视频号助手 → 数据中心 → 视频数据、关注者数据 → 下载表格 | 视频数据中的单篇数据，保留导出的统计窗口，不与另外两端的作品累计直接相加 |

正式入口的原始下载保存在 `output/operations/live-capture/<日期和时分秒>/`，人工导出保存在 `operations/current/YYYY-MM-DD/`。两处都留在本机。采集记录标明平台、原文件名、后台页、账号范围、采集时刻及平台时间段。有多个批次时加时分，保留旧文件。评论保留内容与作品号，昵称、账号 ID 和个人信息只留受限原件。没有作品号时用平台、规范化标题、发布时间和形式复核匹配，冲突则保留待查。播放／观看、图文／视频、滚动窗口／累计以及账号关注／作品归因各按源字段记录。把去标识的作品行和账号日表连同来源、观察时刻、原口径、作品标识、发布版本或明确的缺项追加到 observations/ 并提交 Git。平台原始的空白、短横线和 0 各自保留，既有观察继续可读。

每轮启动时复用现有后台浏览与导出能力采三端，访问受限时注明最近可用快照。运行 `uv run python operations/diagnose.py operations/observations/<日期>-work-rows.json` 复算完播、点赞、收藏分享及归因率。同一作品行有精确分母才派生。用 `--compare 作品号 对照作品号` 查看同批次差异与待核查方向。同一来源同日再采样时在新增快照填 `batch`，单篇详情的实际采样时间仍逐篇保留。把候选上传版、实际龄期、长度及流量来源核对后，再结合逐段声画判断可能的问题。抖音 2 秒跳出仅在确认与留存互补时换算，其余沿用各端口径。 [12 月 23 日复采和诊断](observations/2026-12-23.md)

外部研究和实际选题应用随作品增量追加。 [卷尺研究](research/2026-12-23-tape-measure-zero.md) · [摇头风扇公开原片及同作者对照](research/2026-12-23-fan-oscillation.md) · [水泵钳选题与在售型号研究](research/2026-12-23-cobra-pliers-pivot.md)

发布回执到达后补进 [新片登记](works.md)，再按实际采样龄期回填 [问题台账](issues.md)。前一轮未到采样时间时，一边制作下一集一边保留待验证项。
