# 创作纲领进入正式生产

## 回查基线

本轮从 `cb1e3f8` 开始。用户提供的根目录纲领以原始字节纳入版本，SHA-256 为 `39c88cfbaab97a90806b5ea1f9926015441c03184de934ddc246ff55deee682a`。

| 问题 | 实际执行证据 |
| --- | --- |
| 创作方向没进入新片入口 | `workflow.main` 中 `--next-topic` 原先只输出 `topic_selection.review` 的台账和证据。其 `research_handoff` 从候选问题、已登记资产和可核的装配动作出发。在 `--episode` 执行时，`load_joint_edit` 已经在加载作者写定的剪辑、时间轴和文案，制作器进入配音及渲染，没有补做内容研究的环节。 [入口](../../mechanical_video_next/workflow.py) · [选题](../../mechanical_video_next/topic_selection.py) · [单集执行](../../mechanical_video_next/episode.py) |
| 型号和资料覆盖被当成研究完成条件 | `product_research.discover` 在已有外观、部件、装配、运动凭证后跳过型号查询，只保留输入中已有的观众问题和知识检索。检索上限与型号资料完成适合机械核证子任务。基线缺少向 Producer 明确交回的内容研究语境。 [检索](../../mechanical_video_next/product_research.py) |
| 参考库主要按局部观察查询 | `reference_library.search` 根据关键词查题材、机构和镜头观察。新片立项没有读取用户的整篇设计案例。历史硬盘研究在同一台机器上保存了实际播放区间，迁移取舍主要记录固定参照及拆解镜头。 [缓存索引](../../mechanical_video_next/reference_library.py) · [实际历史观察](system-repair-20261123.md#后续动态复验) |
| 内容设计容易围绕现有动作 | 打气筒稿用六段发现追压缩、阀门和回程，适合演示气路。历史实际画面约 49 秒以单筒和双筒为主要观察对象。单张进纸片从搓纸和分离证据切入，已交付的是分纸主题，普通打印机的文字复制构想没有进入这集。旧样例检验了机械内容的递进，对跨题知识与叙述的迁移验证有限。 [打气筒时轴](../../productions/floor-pump/blueprint.py) · [编码画面观察](visual-content-design-20261203.md#参考片实画) · [打印机研究](../../productions/paper-feed/research.md) |
| 历史字段会干扰新片编排 | 历史 `validate_treatment` 有固定字段，旧 `validate_research` 有八个角度，旧导演文档有三套候选及评分字段。现代 `episode_direction` 实际验证研究、编辑取舍、时间轴和运营证据，`load_joint_edit` 仍可直接加载带哈希的普通文档 Treatment。历史字段继续用于原版本复现。 [创意验证](../../mechanical_video_next/creative_selection.py) · [视觉验证](../../mechanical_video_next/visual_narrative.py) · [导演历史说明](../creative-direction.md) |

Git 中，`33a7077` 和 `1d66d0d` 的契约曾明确从真实使用及设计矛盾出发，把历史转折接入原创建模或档案表现，保留可验证的科学事实和来源。 `54ce43d` 收拢为型号与机构优先的制作方式。 `aa723ab` 把大量内容创作说明放进历史契约，实际新入口改为执行已经写好的单集。 `7e7c8df` 和 `7d1bf3c` 恢复事实、Treatment 与联合时间轴的关联。基线的立项仍没有传递长期纲领，也没有向作者提供可恢复的完整参考案例。

## 修复路径

- 根目录指令、制作契约、相关 Skills 和现有 Agent 角色均引用同一份纲领。Producer 在当前会话先开展研究和完整文案创作，机械核证按文案实际主张提供型号证据。导演从文案安排需要看到的场景和变化。原有历史账本继续按原版本执行。
- `produce --next-topic` 的实际 JSON 首部现在提供根目录纲领的全文及参考案例。开放题和具体题都从同一入口获取内容。型号线索继续进入原有 `research_handoff`。既有剪辑入口进入配音、预演、复看和正式渲染时仍消费作者完成的研究、选择和声画时轴。 [案例库](../../references/creative-cases.md) · [生产契约](../production-contract.md#内容设计)
- 参考案例保留原作、实际观察范围和项目留存资料。3D 打印机原片及机械硬盘公开原作已复查，圆珠笔有原研究和项目成片，普通打印机保留用户给出的具体设计构想。详细覆盖见案例库。

## 验证题材与用法

《保温瓶怎么同时保热和保冷？》从正式开放立项开始。卷尺已有发布记录，保温瓶在当前台账及已查的作品和制作目录无成片记录。新片采用探索性选题，保留双平台同一成片和抖音关注转化的验证指标。

完整文案从同一室温下方向相反的热交换开头。杜瓦为研究低温液体寻找保冷办法，构成进入双壁结构的历史动机。抽气之后仍有热辐射，所以从实验室转到烤箱，再回到反光瓶壁。瓶口把固体传导路径和日常开盖连起来，最后回到茶水、冰水与预热预冷。3D 打印机参考的熟悉物品联想和硬盘案例的跨尺度组织进入本片表达。所有画面使用原创场景。 [文案](../../productions/vacuum-flask/narration.txt) · [研究和来源](../../productions/vacuum-flask/research.md) · [Treatment](../../productions/vacuum-flask/treatment.md) · [Blueprint](../../productions/vacuum-flask/blueprint.py)

正式开放题和具体题入口均实测返回从同一文件读出的纲领全文及案例正文。全量回归 666 项，658 项通过、8 项跳过。测试使用本机可用磁盘，单次设置 20 GiB 工作预算以容纳已有约 12 GB 缓存，原默认配置照旧。

## 有声预演与修订

正式入口生成 131.5 秒有声预演及 384 像素宽手机版。初版 SHA-256 为 `fc92a04b7d29e926bf4c0aecb6520ef5177edf8ff653592f8d478804ac339212`。沿成片顺序取样发现前半段各组同框缺少与知识变化对应的焦点，以及外盖动作出画。复修在实验台、粒子近景、烤箱、反射层和瓶颈之间明确安排观察变化，拉开外盖与桌上茶杯位置。现行有声动稿 SHA-256 为 `7f607b41629f545c9f077184890879d7ca3301df7e09a162a0d9bfb6a54fe7bc`，机械事件及全片解码检查通过。 [有声预演](../../output/vacuum-flask/保温瓶为什么能同时保热和保冷-preview-7.mp4) · [时码观察记录](../../work/vacuum-flask/episode/preview/audience-review.json)

预演在 6.8–14.7 秒给冷热相反的方向，18.2–33.5 秒给历史容器的蒸发和双层壁，37–54 秒给夹层抽气对照，59.1–73 秒从烤箱切回银色反光壁，78–90 秒显示瓶口连接和敞口，100–108.5 秒显示一盖两用，121.6 秒后将知识回收到预热预冷。抽帧可复查各段内容变化。持续原速观看、主观听审和普通观众的理解待确认。

正式入口运行时发现 Blender 场景工厂重置清掉了新片质量档位回调。用 Blender 自带的持久回调保留现有档位应用，修订动稿的七个镜头均写出 draft 回执。夹层、瓶颈和塞子用已有机械核证函数求值，封闭事件的容差包含 Blender 的浮点误差。 [渲染档位](../../blender/episode_visual_defaults.py) · [机械核证](../../productions/vacuum-flask/mechanics_review.py)
