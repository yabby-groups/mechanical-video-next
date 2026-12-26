> 此处保留上一轮 popsci 的原始迁移报告。文中旧目录与原报表指向源仓当时的文件布局，主库入口和逐件恢复路径参见 [本轮整合复核](../../migration.md)。

# 历史运营资产迁移核查 · 2026-12-21

新项目当前运营从 [运营入口](README.md) 恢复。冻结档案保留相对路径。迁移读取 GitHub 的 mechanical-video-next main，远端实拉为 b8cc678ef0a67d10796107c4434cf60b8fb586db。本机 mechanical-video-next-new 另有未推送的 7bbc16d，主要运营档案和 ignored 产物在这个检出。还核对 mechanical-video-next、旧 mechanical-video 的制作复盘和发布团队的 xiaohongshu-workflow。原仓用只读方式取数据。

## 验证数

- [逐件清单](migration-manifest.json) 的当前档案 2,910 件，另有 Git 里的 159 件旧版本，合计 3,069 件。逐件复算 SHA-256、长度与复制件一致。上游与本机关联目录做字节比较，另存远端与本机有差异的一个发布文档。源提供的采样日期、统计字段、引用及原始修订不做改写。清单里的文件系统修改时间只用于溯源。
- remote 工作台账有 105 项，52 项携带 publication 信息，包含各自状态。台账 51 条本地媒体路径，26 条同名同路径复核，另外 25 条的旧版本未找到，其中 11 条同路径目录有其他版本或同名异路径样本，需结合既存校验值核实。已有媒体有原片、发布包、候选、历史对照和参考截图，合计约 4 GiB，本机保存。 [逐作品关联](work-linkage.json)
- analytics 下保留历史单项运营记录，原仓 docs/plans/evidence 下的 82 个 XLSX/CSV 已逐个解析。46 份抖音表 3,127 行，作品首发或采样数据列的最早至最晚日期为 2025-05-08–2026-12-19。30 份小红书表 3,178 行，2026-11-03–2026-12-18。6 份视频号表 98 行，2026-11-20–2026-12-19。行数包含重复采样、周/月日表以及原表说明行，不折算作品量。12 月 21 日新导出另计。 [原始报表目录](archive/mechanical-video-next-new/docs/plans/evidence) · [新快照](observations/2026-12-21.md)
- 保留旧本机 content-experience.json 的 12 个导出记录、925 条快照、6 个实验、5 条分析。另有近日报告与后端采样、主题发现批次、观众需求、评论证据、备选题、知识案例、运营实验及阶段回执。旧抖音和小红书仓内单独查到 7 条及 12 条发布回执，本地采集库还保留历史发布与明细。 [原始经验账](archive/mechanical-video-next-new/output/operations/content-experience.json) · [当前问题与证据入口](issues.md)
- 迁移清单的旧版本分别来自选题台账、报表/运营记录、早期发布台账及旧制作复盘的 Git blob，内容和 Git 对象出处已核。具体版本保存在本机 operations/versions/。浏览器原文、报表、评论原件和历史媒体受到本机目录权限与 Git 忽略规则保护。

## 2026-12-22 · 从新项目恢复

| 资料 | 版本库中的恢复入口 |
| --- | --- |
| 历史作品观测 | [925 条原口径抖音快照](observations/historical-douyin-observations.jsonl) 每行一条，925 条均有源作品标识，15 条未记录采集时刻。保留回传字段和源行，包括重复观察与缺测项。12 个导出记录、6 个实验、5 条分析及其余上下文见 [经验账上下文](observations/historical-douyin-context.json)。 |
| 历史报表 | 82 份按原工作表和行保存，共 6,403 行（除表头）。[抖音 46 份](observations/historical-reports/douyin.jsonl) · [小红书 30 份](observations/historical-reports/xiaohongshu.jsonl) · [视频号 6 份](observations/historical-reports/wechat_channels.jsonl)。每条报表记录保留原路径、字节数、SHA-256、列头和源表中可见的时段及作品标识。没有来源支撑的精确采集时间和上传版本留空。82 份均已对原件复算哈希。 |
| 上游旧版本和本机研究 | [逐件恢复索引](observations/historical-recovery-index.json) 有 287 项，覆盖清单中的 159 个 Git 旧版本及 128 件本机研究/实验材料。264 件为隐私处理后的文本，20 件指向内容相同的版本库文件，3 件媒体只保留本机原件及哈希。用 `original_path`、`git_blob` 与 `retained` 追溯，应以原件校验值核对原件。 |
| 新项目数据 | [12 月 21 日三端十份原表提取](observations/2026-12-21-export-rows.json) · [12 月 22 日三端作品行](observations/2026-12-22-work-rows.json) · [发布登记](works.md) · [持续观测](README.md)。 |

普通恢复从本仓库克隆后读取运营入口及上述路径。账号范围用稳定代号，本机路径、链接会话参数、联系方式和账号会话字段留在受限原件。保留能够公开/关联的作品标识。源工作簿日期和时段优先，`date_labels_from_path` 仅是路径标注，`collected_at: null` 表示没有核实到精确采集时刻。

原件备份范围包括 `operations/current/`、`operations/versions/` 和清单列明的 `operations/archive/` 原始资料。将这些路径按仓库相对层级备份到用户控制的加密 Time Machine 外置盘或加密卷，备份完成后从备份抽取报表核对 SHA-256。恢复时先克隆项目，把解密文件按相对路径复制回工作树，再按 [迁移清单](migration-manifest.json)、[恢复索引](observations/historical-recovery-index.json) 和新采样文件里的原件哈希校验。账号凭证继续由平台登录及系统凭证管理。本轮查到 Time Machine 本机目标，独立加密副本需在有可用备份盘时验明。

## 已知缺口

- 较早邻仓报告引用的 07_运营/evidence 在工作树缺失。已从旧 Git 提交 4cda4ad 恢复 32 件 10 月资料到原路径，旧机械仓 docs/analytics 和小红书采集库另有补证。11 月 27 日等报告引用的部分未入 Git 截图仍未找到。旧机械仓曾把非最终媒体和生产源文件清除，历史报告记载其范围。
- 有些平台只导出近七日单篇、近期发布或用户授权可见范围。未取得全时期的视频号逐篇原表和完整粉丝画像。无法核出台账所缺 25 个媒体版本的实际上传字节、全部原始评论或发布时外部作者粉丝数。旧文件路径、候选版本、公开作品和时间戳保留。
- 跳过生产脚本、技术架构、模型/灯光等生产素材和运行态缓存。未复制会话认证、账号凭证、任务 SQLite 或无关操作日志。旧文章里有指向这些材料的历史链接。迁移后的创作按本项目 Skill，历史材料在本项目本地可独立读取。
