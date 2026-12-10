# 君哥拆机器选题台账

「君哥拆机器」依据创作纲领，从真实物品、机器、技术和科学现象发现值得讲的原理。抖音为主运营平台，小红书为辅助分发平台。Producer 结合外部作品、当前需求、可见发现和独立构思定一个题，两平台共用同一条原创成片。标题、文案、封面和标签可按平台调整。 [创作纲领](../../CREATIVE_MANIFESTO.md) · [选题台账](register.json)

## 每轮选题

1. 收集同一平台、同一账号的全部可获取历史作品以及账号画像、趋势和来源。作品累计归因、账号新增与净增、当前存量和活跃度各按平台原口径记录。
2. 用粉丝端的观看、互动、回访和取关观察存量。用非粉丝触达、留存、推荐与搜索、传播及归因关注观察增量。保留那些高播放低转化、较低观看高转化、粉丝占比高但规模小的对照。比较同平台同龄、相近片长和形式的样本，记录缺测和来源窗口。
3. 当前优先吸粉。用抖音相近龄期与形式的归因新增关注数和每千播放归因新增关注检验创作假设，通过触达、留存和主页访问追查反复出现的转化问题。用账号净增粉看整体方向。个别高传播、高转粉或低表现作品用于提出问题，题材与表达取舍需结合独立证据。
4. 从评论、当前平台推荐、跨领域作品、真实检索、原厂演示、实物观察和自主研究发现候选，可提出台账外的题。比较独立创作者的高传播作品和同类普通作品，核对实际内容、可见知识、原创空间、证据和观众问题。分别记录历史匹配、活跃证据、需求、潜在新观众、触达、转化和机械可行性。用核心问题、可见因果、已解释知识和历史画面查重。台账内标为研究中的题也可能已有候选片，结合案例库和实际媒体核对已讲内容。旧题延伸要有新问题和可见的新证据。
5. 按抖音当前目标排一份核心、相邻和探索候选。每条记录存量与增量假设、机械发现和发布后验证指标。按本轮创意问题和可获得的证据安排，保留无历史表现的探索题。 [首轮实验](../plans/content-experiments-20261130.md)
6. 用户点题时以所指定的题为入口，记录可查的历史关系及受众假设。开放选题缺平台字段时可用 `exploration`，记录缺证与实质竞争。

## 默认入口与本地证据

```sh
uv run python -m mechanical_video_next produce --next-topic
uv run python -m mechanical_video_next produce --next-topic '咔嗒式扭矩扳手'
uv run python -m mechanical_video_next produce --next-topic --account-evidence path/to/account-evidence.json
```

先用 `import-operations` 导入最近的抖音作品表。入口将同龄样本、案例与相关实验纳入选题证据。默认读取本地 `output/audience-selection/latest.json`。建议将它指向日期目录下保留的 `account-evidence.json`。可重复传入 `--observations` 以纳入新快照，`--as-of` 按上海时区筛选。没有账号证据时仍给出候选和历史比较，并显示当轮决定需复查。旧 `output/creation-upgrade/operations-observations.json` 仍可作为部分观察。

账号证据新版本为 3，继续使用带时区的 `observed_at`，以及以 `{path, sha256}` 绑定的 `sources` 和 `observations`。`accounts` 保存分平台观测和指标口径。

`decision` 记录唯一 `topic`、`primary_platform: "douyin"`、`mode`、`decided_at`、`evidence_ids`、`stock_hypothesis`、`growth_hypothesis`、`verification` 和 `uncertainty`。`operating_goal` 记录 `stage`、`objective`、`core_audience_evidence`、`metric`、`reason` 和 `evidence_ids`。`supporting_observations` 按 `platform`、`finding` 和 `evidence_ids` 记录辅助观察。`compared` 每项记录 `topic`、`content`、`feasibility` 和 `disposition`。单份 `portfolio` 以最终选题开头，每项含 `topic`、`role`、`stock_hypothesis`、`growth_hypothesis`、`mechanical_discovery` 和 `verification`。

旧版证据仍可验证历史单集。默认选题入口遇到旧决定会提示复审，新增抖音观测晚于已审证据也会提示复审。较新的辅助平台观察可继续供复盘参考。

默认运营归档里的本地视频已移走时，立项结果在 `unavailable_local_media` 报告对应条目，保留独立核验的运营指标并提示复审。显式传入的归档及仍在磁盘的文件继续核对完整绑定。

调用从 `workflow.main` 到 `topic_selection.review`，由 `feedback` 读取并汇总完整历史、两周组合及 24/72/168 小时实测窗口。入口在结果最前面提供 [创作纲领](../../CREATIVE_MANIFESTO.md) 全文及 [用户参考案例](../../references/creative-cases.md)。Producer 继续开展内容研究，选中后由 `product_research.topic_handoff` 附上具体型号及动作的检索线索。将入口返回的 `episode_topic_selection` 放入新片联合时间轴的 `creative.topic_selection`。正式入口在 `load_joint_edit` 校验决定、证据内容和哈希。历史时间轴仍按原契约运行。

候选的 `production_basis` 列出同题已登记资产、资产查找顺序及可继续展开的视觉发现。对照资料、使用范围和镜头需求核实资产后，用选定产品的观察、设计取舍和视觉证据安排片长。 [视觉资产注册](../visual-assets.md)

发布后以同一正式 MP4 关联两平台作品，分别追加约 24、72 小时、7 天快照。抖音优先采粉丝观看和互动、非粉丝触达和留存、两秒跳出、五秒留存、均播、推荐、归因关注效率、取关和净增。用抖音同龄结果验证创作假设，小红书结果单独作参考。保留原发布时刻、平台 ID、来源时间和各字段自己的统计窗口。指标缺失用 `null` 或 `UNKNOWN`。总量和分层数据时点与分母一致时再计算关注效率。每轮复查核心与相邻组，保留历史证据版本。本地原档、后台数值、粉丝信息和当前决策版本放在 Git 忽略的运营目录。

## 后续候选

| 题材 | 产品应用 | 开场与后续知识 | 证据与当前缺口 |
| --- | --- | --- | --- |
| 咔嗒式扭矩扳手 | 五金工具 | 手柄首次偏转，继续加力读数仍升。拆预载与触发，衔接旧棘轮的另一个使用问题 | 三平台有互相呼应的问题，原厂确认偏转和过扭。同柄内部与低档实拍待补 |
| 手动变速箱同步器 | 汽车交通 | 并排数转速，拨套先被挡住，之后接齿。展开传力、匹配和失效条件 | 抖音有具体换挡追问，T-5 WC 有维修资料。实物版本和完整接触待核 |
| 缝纫机锁式线迹 | 家居、工业 | 已有候选覆盖抓环与收线。延伸可从布料拉伸追到针迹的路径余量 | 抖音旧同题互动与检索线索。同型号旋梭相位与实物试缝待核 |
| 开放式差速器 | 汽车交通 | 两轮走过不同路程，桥壳内行星齿轮改变两侧速度，再看低附着 | Eaton 有原厂说明。单题需求及同件低附着实测待核 |
| 外球笼等速万向节 | 汽车交通 | 半轴折出角度仍同步转，沿钢球和保持架说明角度与传力 | GKN 区分内外端。轨道及摆角须核同件，直接需求 UNKNOWN |
| 自行车后拨链长补偿 | 骑行户外 | 前后轴位相同，换飞轮片时导轮臂转动，解释链长和容量 | 小红书有自行车机构邻域提问，源自旧规划。具体型号及传动组合待查 |
| 螺旋扶梯 | 工程建筑 | 台阶内外侧走不同路，前进仍保持站立面，延伸导轨与回程 | 小红书有同题样本。缺原厂内部双侧路径和完整回程 |
| 鲁珀特之泪的裂纹 | 材料科学 | 同一滴玻璃的粗头承压，沿细尾观察整滴破碎，再解释残余压应力 | 有论文、外部实画及普通对照。同题官方推荐和本账号转化 UNKNOWN |
| 涡旋压缩机 | 工业、家居 | 染色气室向中央变小，展示吸气、压缩、排气和防自转 | 有 Copeland 资料入口。防自转件和同型号密闭时序待核 |
| 挖掘机轴向柱塞泵 | 工程、工业 | 同转速切换两种斜盘角，柱塞行程明显不同，解释排量控制 | 有 Rexroth 线索和流体邻域旁证。需同泵滑靴、配流和连续行程 |
| 马桶进水阀 | 家居 | 浮杯轻移便停进水，拆先导和主阀动作，与皂液泵补液比较 | Fluidmaster 旧研究可复用。版本差异与直接需求待核 |
| 打印机单张分纸 | 数码、办公 | 三张纸标不同颜色，只让顶张通过，解释分离、双张及磨损 | iFixit 问题线索。取纸模块、分离材料与同型号故障原因待核 |
| 机械硬盘磁头执行器 | 数码 | 摇臂快速跨轨又稳定循轨，延伸驱动与位置反馈 | YouTube 题材入口。盘片、执行器来源及伺服示意范围待核 |
| 柜门多连杆铰链 | 家居 | 门边先让出再旋开，画两种路径和碰撞位置 | Blum 有 110° 资料。与滑轨、闭门器及垃圾桶对照，优先讲避让 |
| 纺车轮交叉排线 | 骑行户外 | 线杯折返，两圈不同朝向交叉，对比导程和排线密度 | Shimano 线索。同款排线机构、曲线和真实需求待查 |
| 机械表擒纵与摆轮 | 精密仪器 | 擒纵轮每摆前移一齿，分别展示锁住和补一次冲量 | Seiko 资料入口。与航海钟工作稿比增量，具体机芯接触待核 |
| 双小齿轮电动助力转向 | 汽车交通 | 同一齿条上两枚小齿轮分别推，说明人工输入、助力及反馈 | 有 Bosch 方案线索。完整同件传力待查，单题需求 UNKNOWN |
| 汽车附件皮带自动张紧器 | 汽车交通 | 皮带受扰时张紧臂偏摆后回稳，比较定位张紧与运行补偿 | 有 Gates 资料线索。与 Voron 张紧总成查增量，需同件阻尼实证 |
| 热磁断路器机械脱扣 | 工程、工业 | 慢热过载和瞬时电磁动作触发同一释放点 | 有 Eaton 型号资料入口。需核两路脱扣结构，表达用可证的非带电机构演示 |
| IBM 打字机字球 | 办公、精密仪器 | 字球转动又倾斜，选择字符后才打到纸上，展开编码与回位 | 博物馆资料线索。具体代际、实际传力与单题需求待核 |
| 3D 打印自动多色换料 | 数码 | 旧线退出、选择器对准另一路、送入新线 | Prusa 确认自动五色换料。同机型内部时序待核 |
| 磁带恒速走带 | 精密设备 | 卷径改变时，磁头处的磁带仍等速 | Sony 卡座有型号资料入口。主导轴与收卷路径待核 |

## 每轮补采与创作

开放入口会尝试读取登录态抖音指数的实时与飙升榜首屏。自动读取有超时，间隔内复用结果。平台功能失联时，返回当次状态和仍可使用的旧观察，然后继续账号分析、候选比较和自主探索。用 `--refresh-discovery` 手动重试，用 `--offline-discovery` 使用本地证据。账号和平台数据均写在 Git 忽略的 `output/operations/topic-discovery/` 和原运营目录。指定题与按日期复盘沿用原模式。

手机端把截图放到 `output/operations/topic-discovery/inbox/`，也可在 Codex 对话附图。Producer 首次运行看到 `discovery.mobile.pending` 后，逐张打开预览，识别实际栏目、话题、顺位、逐字标签、作品数、参与人数和采集时间。对话里能读取附件文件时可用 `--mobile-screenshot <文件>` 入队。共享文件夹可用 `MECHANICAL_DOUYIN_INBOX` 一次配置，或用 `--mobile-inbox <目录>` 临时读取。截图按原始字节保存至同一运营目录下的 `screenshots/`。使用 Codex 的图像理解完成转录，CLI 负责排队、校验、去重和保存。用户只需提供图。

`为你推荐` 用于观察账号相关性，`实时追热` 用于观察时效，`官方活动` 用于判断参与条件和内容匹配，`大家在搜` 用于还原问题，粉丝栏目使用截图中的完整名称。高热播放、高热涨粉、高热点赞保留为推荐标签。作品数、参与人数、播放、点赞和归因新增关注各保留原口径。只有转录时用 `user_transcription`，记录实际收到或登记时间，并将截图时间记 UNKNOWN。

Producer 用 `--discovery-input <batch.json>` 导入观察和候选转化。一个批次含 `version: 1`、带时区的 `recorded_at`、`signals` 和 `candidates`，可分别导入。观察含稳定的 `key`、`platform`、`type`、`original`、`observed_at`、`scope`、`credibility`、`metrics`，按需带原始 `url`、`expires_at` 和 `evidence: {path, sha256}`。手机类型为 `mobile_inspiration`，增补 `column`、`observation_basis`；标签、作品数、参与人数与顺序存 `metrics.recommendation_labels/works/participants/rank`。截图用 `screenshot` 并绑定原图。滚动榜和手机样本分别按观察范围设置复查时间，逾期仍可看到先前版本和日期。多个账号分别保留来源标识，避免混用。

候选沿用台账的 topic 条目。用 `id`、`origin`、`signal_ids`、`audience`、`conversion`、`feasibility` 和 `disposition` 记录转化。新的 `topic` 提供台账字段，旧题直接引用已有 ID。查看 `discovery.research`、`historical_comparisons` 和独立研究，人工判断核心问题、视觉因果与知识增量是否重合。来源可用 `douyin_demand`、`douyin_mobile`、`peer_work`、`account_extension`、`original_exploration`、`other_platform`。使用对照内容和证据形成同一份账号决定。 `decision.discovery` 绑定转化批次、所用信号版本及来源组，正式入口验证后输出 `episode_topic_selection`。手机转录入池只是研究证据，最终理由以本轮比较为准。

定稿时可在候选的 `publication` 记录经 Producer 核对的 `title`、`body`、`tags`、`match_reason` 和 `mobile_signal_ids`。指定题查询会复查已记录话题的观察时间，返回仍有效的匹配。发布时按实际 App 可选项复核标签，保留经授权实际使用的话题。

从榜单、搜索、案例或评论发现疑问时保留 `scope` 和 `metrics` 原口径。复查 `history` 中各次榜单或作品观测，同一来源、口径与范围内才讨论升降。单次名次、模糊匹配、当下粉丝数与历史发布时粉丝数有各自的证据范围。把本轮最有意思又可在画面理解的发现带到 `treatment.md`，查普通同题内容是否已解决同一问题，再用实际画面判断本集兑现到哪里。

单集可保留用于决定的原始批次，并在 `decision.discovery` 中相对 `account-evidence.json` 绑定文件。入口将相同内容哈希的单集副本与导入副本识别为同一证据。重新观察或转换候选时追加批次，保留已有决定所绑定的字节。

完成视频后用批次的 `productions` 记录 `topic`、`format` 及带哈希的 `timeline`、`media`。入口把已完成的本地题从待做候选移到历史，保留已使用的源头。发布后给真实快照绑定本集 `topic_id` 和平台作品 ID。知道实际发布话题时，在 JSON 快照带 `publication_topics` 字符串列表，继续使用 `import-operations`。 `discovery.outcomes` 返回约 24、72、168 小时实测匹配。`source_cohorts` 按平台、账号、形式和片长档提供播放、赞、评、藏、分享及归因关注的实测覆盖数与中位数。结合实际龄期、发布时间和适用样本比较，缺少足够可比样本就累计。
