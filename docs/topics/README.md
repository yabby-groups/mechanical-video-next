# 君哥拆机器选题台账

「君哥拆机器」以真实机械、机器、设备、工具与有工程设计价值的产品为创作主体。科学、历史、工艺与设计问题沿具体机器自然延伸。抖音与微信视频号为核心运营平台，小红书为辅助分发平台。Producer 结合独立构思、观众需求与知识价值定题，各平台共用一条原创成片，各自优化包装。 [创作纲领](../../CREATIVE_MANIFESTO.md) · [选题台账](register.json)

2026 年 12 月启动 7–10 条阶段实验，整体约 80% 机械和工程产品、15% 与其紧密关联的科学和工程、5% 有充分创作理由的探索。优先研究日常、工业、工程、汽车、精密机械和工具。关联较弱的纯现象暂列探索，保留有证据的例外。比例只用于本阶段组合观察。 [实验与审计](../plans/mechanical-core-recovery-20261213.md)

## 每轮选题

开放题先从抖音近期真实作品出发。比较高互动作品与同作者或同类普通作品，实际观看可访问原片。从观众愿意停留的现象、动作和知识发现原创机会，再用台账查重。播放和观看覆盖缺失记为 UNKNOWN。检索热度与作品互动分别记录。

1. 收集同一平台、同一账号的全部可获取历史作品以及账号画像、趋势和来源。作品累计归因、账号新增与净增、当前存量和活跃度各按平台原口径记录。
2. 用粉丝端的观看、互动、回访和取关观察存量。用非粉丝触达、留存、推荐与搜索、传播及归因关注观察增量。保留那些高播放低转化、较低观看高转化、粉丝占比高但规模小的对照。比较同平台同龄、相近片长和形式的样本，记录缺测和来源窗口。
3. 当前优先吸粉。用抖音相近龄期与形式的归因新增关注数和每千播放归因新增关注检验创作假设，通过触达、留存和主页访问追查反复出现的转化问题。用账号净增粉看整体方向。个别高传播、高转粉或低表现作品用于提出问题，题材与表达取舍需结合独立证据。
4. 从评论、当前平台推荐、跨领域作品、真实检索、原厂演示、实物观察和自主研究发现候选，可提出台账外的题。比较独立创作者的高传播作品和同类普通作品，核对实际内容、可见知识、原创空间、证据和观众问题。分别记录历史匹配、活跃证据、需求、潜在新观众、触达、转化和机械可行性。用核心问题、可见因果、已解释知识和历史画面查重。台账内标为研究中的题也可能已有候选片，结合案例库和实际媒体核对已讲内容。旧题延伸要有新问题和可见的新证据。
5. 按抖音当前目标竞争核心、相邻和探索候选。结合创意和证据定题，判断第一次听到的观众能获得什么，首个发现之后还有什么值得追问或转述，和哪些既有作品共享观看价值。查外部样本的原作、作者计数、日期与可见评论，缺证写 UNKNOWN。
6. 用户点题时以所指定的题为入口，记录可查的历史关系及受众假设。开放选题缺平台字段时可用 `exploration`，记录缺证与实质竞争。

用选题比较指引实际研究和文案。结合作品想讲的知识，自由探索设计取舍、工艺、科学原理和人的使用问题。内容确认后再决定哪些关系用原创三维、图解或实验证明。 [内容设计](../production-contract.md#内容设计)

## 默认入口与本地证据

每轮用 `uv run python -m mechanical_video_next produce --next-topic --operations-brief` 恢复三端最新可用数据、未解决问题、历史经验及外部研究。仅查看本地快照加 `--offline-discovery`。完整来源、候选比较和制作交接用下列命令。对照[作品及问题台账](../../operations/README.md)的时间、平台和版本。片长和制作节奏沿用[制作契约](../production-contract.md)，阶段比例只供复盘。

```sh
uv run python -m mechanical_video_next produce --next-topic
uv run python -m mechanical_video_next produce --next-topic '咔嗒式扭矩扳手'
uv run python -m mechanical_video_next produce --next-topic --account-evidence path/to/account-evidence.json
```

默认入口从 `docs/plans/evidence/operations-YYYYMMDD/` 导入可用的三平台作品表，重算完整账号周期，与本地可用观测合并。`operations_archive` 输出实际来源、哈希、采集时间、统计窗口、各平台最新日期及读取错误。精确采集时刻在同目录的 `import.json` 声明。时间缺失的作品表可用于累计观察。`--as-of` 按上海时区回放，显式提供 `--account-evidence` 或 `--observations` 时以指定证据运行。本地 `output/audience-selection/latest.json` 保留 Producer 的工作决定。早于最新入库归档时，入口提示复审。旧 `output/creation-upgrade/operations-observations.json` 仍可补充历史观察。

账号证据新版本为 3，继续使用带时区的 `observed_at`，以及以 `{path, sha256}` 绑定的 `sources` 和 `observations`。`accounts` 保存分平台观测和指标口径。

`decision` 记录唯一 `topic`、`primary_platform: "douyin"`、`mode`、`decided_at`、`evidence_ids`、`stock_hypothesis`、`growth_hypothesis`、`verification` 和 `uncertainty`。`operating_goal` 记录 `stage`、`objective`、`core_audience_evidence`、`metric`、`reason` 和 `evidence_ids`。`supporting_observations` 按 `platform`、`finding` 和 `evidence_ids` 记录辅助观察。`compared` 每项记录 `topic`、`content`、`feasibility` 和 `disposition`。单份 `portfolio` 以最终选题开头，每项含 `topic`、`role`、`stock_hypothesis`、`growth_hypothesis`、`mechanical_discovery` 和 `verification`。

旧版证据仍可验证历史单集。默认选题入口遇到旧决定会提示复审，新增抖音观测晚于已审证据也会提示复审。较新的辅助平台观察可继续供复盘参考。

默认运营归档里的本地视频已移走时，立项结果在 `unavailable_local_media` 报告对应条目，保留独立核验的运营指标并提示复审。显式传入的归档及仍在磁盘的文件继续核对完整绑定。

调用从 `workflow.main` 到 `topic_selection.review`，由 `feedback` 读取并汇总完整历史、两周组合及 24/72/168 小时实测窗口。入口在结果最前面提供 [创作纲领](../../CREATIVE_MANIFESTO.md) 全文及 [用户参考案例](../../references/creative-cases.md)。Producer 继续开展内容研究，选中后由 `product_research.topic_handoff` 附上具体型号及动作的检索线索。进入整集制作后，将入口返回的 `episode_topic_selection` 放入新片联合时间轴的 `creative.topic_selection`。正式入口在 `load_joint_edit` 校验决定、证据内容和哈希。历史时间轴仍按原契约运行。

候选的 `production_basis` 列出同题已登记资产、资产查找顺序及可继续展开的视觉发现。确定内容和镜头需求后，按资料和使用范围核实资产。 [视觉资产注册](../visual-assets.md)

发布后以同一正式 MP4 关联各平台作品，分别追加约 24 小时、72 小时和 7 天快照。采集播放、推荐、非粉触达、2 秒跳出、5 秒留存、均播、完播、点赞、评论、收藏、分享、主页访问、归因关注、千播归因关注和账号净增。以抖音同龄结果验证创作假设，小红书按自身口径独立观察。保留原发布时刻、平台 ID、来源时间和各字段自己的统计窗口。缺失填 `null` 或 `UNKNOWN`。总量与分层数据的时点和分母一致时再计算关注效率。从评论原话中寻找观众说清了什么、理解发生了什么变化、还有哪些问题。将有证据的结果追加到现有经验库，保留反例和未验证假设。本地私有粉丝材料和当前工作副本沿用 Git 忽略的运营目录。

## 后续候选

| 题材 | 产品应用 | 开场与后续知识 | 证据与当前缺口 |
| --- | --- | --- | --- |
| 咔嗒式扭矩扳手 | 五金工具 | 手柄首次偏转，继续加力读数仍升。拆预载与触发，衔接旧棘轮的另一个使用问题 | 三平台有互相呼应的问题，原厂确认偏转和过扭。同柄内部与低档实拍待补 |
| 手动变速箱同步器 | 汽车交通 | 并排数转速，拨套先被挡住，之后接齿。展开传力、匹配和失效条件 | 抖音有具体换挡追问，T-5 WC 有维修资料。实物版本和完整接触待核 |
| 缝纫机锁式线迹 | 家居、工业 | 已有候选覆盖抓环与收线。延伸可从布料拉伸追到针迹的路径余量 | 抖音旧同题互动与检索线索。同型号旋梭相位与实物试缝待核 |
| 螺旋扶梯 | 工程建筑 | 台阶内外侧走不同路，前进仍保持站立面，延伸导轨与回程 | 小红书有同题样本。缺原厂内部双侧路径和完整回程 |
| 马桶进水阀 | 家居 | 浮杯轻移便停进水，拆先导和主阀动作，与皂液泵补液比较 | Fluidmaster 旧研究可复用。版本差异与直接需求待核 |
| 打印机单张分纸 | 数码、办公 | 三张纸标不同颜色，只让顶张通过，解释分离、双张及磨损 | iFixit 问题线索。取纸模块、分离材料与同型号故障原因待核 |
| 机械硬盘磁头执行器 | 数码 | 摇臂快速跨轨又稳定循轨，延伸驱动与位置反馈 | YouTube 题材入口。盘片、执行器来源及伺服示意范围待核 |
| 纺车轮交叉排线 | 骑行户外 | 线杯折返，两圈不同朝向交叉，对比导程和排线密度 | Shimano 线索。同款排线机构、曲线和真实需求待查 |
| 机械表擒纵与摆轮 | 精密仪器 | 擒纵轮每摆前移一齿，分别展示锁住和补一次冲量 | Seiko 资料入口。与航海钟工作稿比增量，具体机芯接触待核 |
| 双小齿轮电动助力转向 | 汽车交通 | 同一齿条上两枚小齿轮分别推，说明人工输入、助力及反馈 | 有 Bosch 方案线索。完整同件传力待查，单题需求 UNKNOWN |
| 热磁断路器机械脱扣 | 工程、工业 | 慢热过载和瞬时电磁动作触发同一释放点 | 有 Eaton 型号资料入口。需核两路脱扣结构，表达用可证的非带电机构演示 |
| IBM 打字机字球 | 办公、精密仪器 | 字球转动又倾斜，选择字符后才打到纸上，展开编码与回位 | 博物馆资料线索。具体代际、实际传力与单题需求待核 |
| 3D 打印自动多色换料 | 数码 | 旧线退出、选择器对准另一路、送入新线 | Prusa 确认自动五色换料。同机型内部时序待核 |
| 磁带恒速走带 | 精密设备 | 卷径改变时，磁头处的磁带仍等速 | Sony 卡座有型号资料入口。主导轴与收卷路径待核 |

## 每轮补采与创作

开放入口会尝试读取登录态抖音指数的实时与飙升榜首屏。自动读取有超时，间隔内复用结果。平台功能失联时，返回当次状态和仍可使用的旧观察，然后继续账号分析、候选比较和自主探索。用 `--refresh-discovery` 手动重试，用 `--offline-discovery` 使用已存证据。允许随仓库保存的观察和比较归档为同一运营日期下的 `topic-discovery.json`，入口与本地 `output/operations/topic-discovery/` 批次合并。私有截图、登录态和工作缓存留在本地。

手机端把截图放到 `output/operations/topic-discovery/inbox/`，也可在 Codex 对话附图。Producer 首次运行看到 `discovery.mobile.pending` 后，逐张打开预览，识别实际栏目、话题、顺位、逐字标签、作品数、参与人数和采集时间。对话里能读取附件文件时可用 `--mobile-screenshot <文件>` 入队。共享文件夹可用 `MECHANICAL_DOUYIN_INBOX` 一次配置，或用 `--mobile-inbox <目录>` 临时读取。截图按原始字节保存至同一运营目录下的 `screenshots/`。使用 Codex 的图像理解完成转录，CLI 负责排队、校验、去重和保存。用户只需提供图。

`为你推荐` 用于观察账号相关性，`实时追热` 用于观察时效，`官方活动` 用于判断参与条件和内容匹配，`大家在搜` 用于还原问题，粉丝栏目使用截图中的完整名称。高热播放、高热涨粉、高热点赞保留为推荐标签。作品数、参与人数、播放、点赞和归因新增关注各保留原口径。只有转录时用 `user_transcription`，记录实际收到或登记时间，并将截图时间记 UNKNOWN。

Producer 用 `--discovery-input <batch.json>` 导入观察和候选转化。一个批次含 `version: 1`、带时区的 `recorded_at`、`signals` 和 `candidates`，可分别导入。观察含稳定的 `key`、`platform`、`type`、`original`、`observed_at`、`scope`、`credibility`、`metrics`，按需带原始 `url`、`expires_at` 和 `evidence: {path, sha256}`。手机类型为 `mobile_inspiration`，增补 `column`、`observation_basis`；标签、作品数、参与人数与顺序存 `metrics.recommendation_labels/works/participants/rank`。截图用 `screenshot` 并绑定原图。滚动榜和手机样本分别按观察范围设置复查时间，逾期仍可看到先前版本和日期。多个账号分别保留来源标识，避免混用。

候选沿用台账的 topic 条目。用 `id`、`origin`、`signal_ids`、`audience`、`conversion`、`feasibility` 和 `disposition` 记录转化。新的 `topic` 提供台账字段，旧题直接引用已有 ID。查看 `discovery.research`、`historical_comparisons` 和独立研究，人工判断核心问题、视觉因果与知识增量是否重合。来源可用 `douyin_demand`、`douyin_mobile`、`peer_work`、`account_extension`、`original_exploration`、`other_platform`。使用对照内容和证据形成同一份账号决定。 `decision.discovery` 绑定转化批次、所用信号版本及来源组，正式入口验证后输出 `episode_topic_selection`。手机转录入池只是研究证据，最终理由以本轮比较为准。

定稿时可在候选的 `publication` 记录经 Producer 核对的 `title`、`body`、`tags`、`match_reason` 和 `mobile_signal_ids`。指定题查询会复查已记录话题的观察时间，返回仍有效的匹配。发布时按实际 App 可选项复核标签，保留经授权实际使用的话题。

从榜单、搜索、案例或评论发现疑问时保留 `scope` 和 `metrics` 原口径。复查 `history` 中各次榜单或作品观测，同一来源、口径与范围内才讨论升降。单次名次、模糊匹配、当下粉丝数与历史发布时粉丝数有各自的证据范围。把本轮最有意思又可在画面理解的发现带到 `treatment.md`，查普通同题内容是否已解决同一问题，再用实际画面判断本集兑现到哪里。

单集可保留用于决定的原始批次，并在 `decision.discovery` 中相对 `account-evidence.json` 绑定文件。入口将相同内容哈希的单集副本与导入副本识别为同一证据。重新观察或转换候选时追加批次，保留已有决定所绑定的字节。

用批次的 `productions` 记录 `topic`、`format` 及带哈希的 `timeline`、`media`。用 `status: "in_production"` 登记预演，正式候选用 `status: "completed"`。入口核验联合时间轴的选题绑定后，可将阶段和文件哈希写回同一台账。修订后用新的媒体哈希再登记。已经发布的作品也可以追加候选修订记录。

```sh
uv run python -m mechanical_video_next produce --next-topic --offline-discovery \
  --discovery-input path/to/batch.json --update-topic-register
uv run python -m mechanical_video_next produce --next-topic --offline-discovery \
  --publication-receipt path/to/publication.json
```

发布回执由 Producer 对照实际平台记录后填写，包含 `topic`、`platform`、`video_id`、`title`、带时区的 `published_at` 以及仓库运营归档下的 `evidence` 路径。可附 `evidence_sha256` 固定证据版本。能核实上传源文件时填写 `uploaded_sha256`，与候选哈希相同才登记为已核实对应。写回后随运营证据一起提交台账。知道实际发布话题时，在反馈 JSON 快照带 `publication_topics` 字符串列表。`discovery.outcomes` 返回约 24、72、168 小时实测匹配。`source_cohorts` 按平台、账号、形式和片长档提供指标覆盖数与中位数。
