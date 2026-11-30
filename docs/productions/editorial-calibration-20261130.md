# 全片创作策略校准

基线为 GitHub `main` 的 `e51fe079cdda6f45294e2b7a4988429f2b53ada3`。本轮沿用「君哥拆机器」的抖音主运营、同一原创成片在小红书辅助分发的方向。开场认知、机械因果、画面与声音的证据均使用实际媒体版本。

## 默认路径与审计结论

| 位置 | 实际调用链与问题 | 本轮处理 |
| --- | --- | --- |
| [episode.py](../../mechanical_video_next/episode.py) · [production_contract.py](../../mechanical_video_next/production_contract.py) | `produce --episode` → `episode.produce` → `render_into`、`assemble`。默认把账本的 60 秒政策用于渲染前和编码后，无法表达有依据的时长取舍。 | 带 `creative` 的新片以 60 秒为通常目标，低于时长给出创作复核提示。历史账本及旧剪辑保留原时长政策。1080p30 编码和实际时钟仍验证。 |
| [pacing.py](../../mechanical_video_next/pacing.py) | `episode.assemble` → `episode_diagnostics` → `analyze`。两秒及五秒没登记机械事件仍会生成问题条目。空窗定位和配音动作错位另外检查。 | 保留两秒、五秒、十秒回看，删除按事件落在几秒内生成的两种问题。保留无观察任务、重复信息和实测语音与事件错位的定位。 |
| [pacing.py](../../mechanical_video_next/pacing.py) · [growth_report.py](../../mechanical_video_next/growth_report.py) | `producer_preview` 输出片与手机版。`producer_observations` 既要求填三个固定窗口，又可把认知全部默认为 UNKNOWN。原报告在每项互动都列出首个机会，容易把观察写成配额。 | 在现有收据标明观察缺项与具体能力缺口。支持哈希绑定的文本和时间轴证据，禁止拿文字证据认定观看效果。允许只写有证据的观察。互动按实际时间记录，不要求每项出现。已经确认的问题仍走原局部修复。 |
| [creative_selection.py](../../mechanical_video_next/creative_selection.py) | `episode.load_joint_edit` → `pacing.validate`、`episode_direction`。整片运营假设也要指定非空镜头清单，容易出现为假设硬指镜头。 | 仍将研究、真实运营证据缺口、假设和发布后验证绑定到本片。镜头级假设才需填具体镜头。创作备选按实际探索记录。 |
| [director.py](../../mechanical_video_next/director.py) · [growth.py](../../mechanical_video_next/growth.py) · [comprehension.py](../../mechanical_video_next/comprehension.py) · [knowledge_progression.py](../../mechanical_video_next/knowledge_progression.py) | 账本 `workflow.stage/handoff` 或 Blueprint 才调用 `validate_treatments`、`validate_growth_design`、`validate_goal_bindings`、`validate_product_plan`、`validate_timeline`。其五项运营字段、开场字段与逐镜知识约定属于版本化记录。上一提交已删除此处两项五秒硬限。 | 保留由历史契约固定的字段与校验。当前入口以 `pacing` 表达同镜观察和需补看的动作，既可用多个景别，也可长镜头。 |
| [joint_timeline.py](../../mechanical_video_next/joint_timeline.py) | `load_joint_edit` → `joint.validate`；测量由 `measure_joint_narration` → `joint.measure`。连续画面、语音不重叠、动作时钟、实测发声溢出及字幕可读性都是媒体一致性要求。 | 保留既有联合时间轴。旁白可跨镜。以原声实测位置安排字幕，增加观察空间时先调独立语音区间和镜头，保持原速机械源帧。 |

[制作契约](../production-contract.md)、[README](../../README.md) 和现有技能共同采用按题材决定的开场、停留与知识取舍。Director 删除按镜头类型分配秒数的参考表。保留 120–180 秒及更长正式片的能力。内容不足应深化真实知识或回到选题。点赞、评论、关注和收藏的建议由可见发现、实际经历和复看的价值决定。现有 Neil 配音、BGM、Blender 串行锁、机械核证和逐镜缓存继续使用。

## 三组开场

从三条实际 A/B MP4 解码音画，并从各版本提取原时钟的 384 像素宽画面。核对成片字幕、源剪辑映射与 Neil 实测区间。以下为编码帧与文本判断，连续观看、实际听感和手机实机感知为 UNKNOWN。

| 题材 | 实际观察 | 采用建议和试听文件 |
| --- | --- | --- |
| 打印机单张分纸 | A 首眼从取纸轮进，颜色关系明确，整机到 5.03 秒才出现。B 从整机翻开纸盘，已能定位滚轮，但约 2–3.50 秒景别几乎只保留纸盘打开后的状态。C 从纸盘已在翻动的位置进入，首句与原整机参照仍在，2.80 秒切取纸，4.20 秒左右的采样已可见蓝纸相对黄纸前移。随后的换角度用于专看分离垫，含有一次状态回到开头的示意。 | 选 C 作为待审版本。整机露出取纸轮后接着转到同一区域，用原模型和 Neil，源动作保持原速。 [A/B](../../output/opening-context/paper-feed-AB.mp4) · [A/C](../../output/opening-context/paper-feed-AC.mp4) · [C](../../output/opening-context/paper-feed-C.mp4) |
| 机械硬盘 | B 的完整外壳、接口和揭盖构成同一空间。2.50 秒已经能跟到盖下的盘片、摇臂和转轴。4.27 秒切到盘面，橙色磁头与圈线同时可见，8.97 秒用位置标记推进解释。实际抽帧未见纯等词镜头，开盖、换圈与定位标记各提供一项信息。 | 保留 B，无需再裁。首句文本自然提出硬盘磁头定位问题，听感 UNKNOWN。 [A/B](../../output/opening-context/hard-drive-AB.mp4) |
| 马桶进水阀 | A 用水箱剖面和首句说明对象，约 1.60 秒已显示水停。B 补足马桶位置，但先看排水与回补，在 7.60 秒抽到停水。C 在 A 的实际开场上用左侧小图定位马桶水箱，3.033 秒进入下一句时移除。停水、随后回看冲水及原首句均沿用 A。 | 选 C 作为待审版本。保留停水直接可见的优势，已有全片及发布版本按原记录继续保存。 [A/B/C](../../output/opening-context/fill-valve-ABC.mp4) · [C](../../output/opening-context/fill-valve-C.mp4) |

| 版本 | SHA-256 |
| --- | --- |
| 打印机 C | `d94f1f0226aff9fea45763f320c56ae874a4fb43c45288b4d2916656d180f983` |
| 打印机 A/C | `f2d916137995d35d378a776a75118de3e365f4336f0c1585619dc56d78ef2a15` |
| 硬盘 A/B | `6fa9401813f771eb1d5a55a075a5f8b3bbc3495a57a78ad9ad7c2b411d84c97d` |
| 进水阀 C | `d86114648a525718df9e875473bc295a0edb771e59eae7759526be32c374584a` |
| 进水阀 A/B/C | `f980cde35b8e637465cd77f1ecd20ae4b3789af9cf6aa9feb18268104ac0a8f0` |

打印机 C 与 A 共用的最后 150 帧像素一致，SSIM 1.000000。进水阀 C 和 A 的解码音频 SHA-256 一致。图示离开后的 461 帧 SSIM 0.997837，包含重新编码差异。

A、B 的来源、各原片哈希和拼接位置见上轮[开场认知回归](opening-context-regression-20261130.md)。专项脚本新增显式参数 `paper-feed-C fill-valve-C`，只生成相应对照。B 文件保留。

## 正常生产验证

`produce --next-topic` 用于核对本期选题和已经完成的成片。以指定题材参数查重后，用默认生产入口制作自动多色换料。对应的本地运营回执随工作区保留。 [本集创作依据](../../productions/multi-filament/operations.md)

型号为 Prusa MK4S 与 MMU3。原厂固件验证退出、对位、压紧、检测和向打印头交接的控制因果。三维画面是教学模型，尺寸和动作速度取定性示意。打印机首句用实际 Neil 旁白交代“这台三维打印机只有一个喷嘴，怎么能在同一层里换好几种颜色？” 本片依次展示单喷嘴换色、五路对一口、共轴送料轮与单路压紧、旧线让出横移空间、SuperFINDA 检测与打印头接力、清料塔处理剩余颜色。互动机会记录在解释发生处，没有额外口播。 [研究与旁白](../../productions/multi-filament/research.md) · [联合时间轴](../../productions/multi-filament/timeline.json)

| 原片时码 | 镜头与知识 |
| --- | --- |
| 00:00–00:11.00 | 单个打印头、双颜色打印件和上方换料器同画面。旧橙线退回，共用出料管随选择器对到蓝线。 |
| 00:11.00–00:24.50 | 借五色线对照五个入口。保留同一观察方向，看选择器怎样沿横轴移动到第三路。 |
| 00:24.50–00:41.40 | 从较低视角看共轴送料轮。第三路轴承逐步靠近，压住料线后蓝线才向前。 |
| 00:41.40–00:56.97 | 以俯角观察退线。先过检测点，再退出横移界面，接着让选择器横移。 |
| 00:56.97–01:10.03 | 由钢珠检测继续沿蓝线走向打印头。用局部剖视看到蓝线从出料管进入送料轮。 |
| 01:10.03–01:25.30 | 拉回热床让清料塔和零件同框。喷头到小塔挤走一段过渡色，再回到打印件。 |

第一版预演的料管悬空、检测点偏小、清料动作太早。更新后用同一构图检查管端跟随、标签与现象、出料位置和相邻切点。再次放大交接镜时确认蓝线只到打印头入口，随即局部补画蓝线进轮，把同句中单独约半秒的短字幕并回原语句。修复后的预演 `93aea010604dd0ac3024caf05fdc5acb9c87905e1cfa575a2e3b3ff5b8ce3e59` 上，5.50 秒检查新字幕，66.20、68.90、69.70 秒检查管端到送料轮。独立机械验证脚本按 Blender 半帧求值，检查线头进入打印头的中心路径。零件形状与尺度是示意。 [预演观察和参与记录](../../productions/multi-filament/preview-review.json)

本集首次完整成片前收到的审片反馈、错误提示、截图和详细修法指导均为 0。Producer 自主发现并复查 5 项，交接镜有 1 次后续返工。用户审片后的参与保持未知，总介入统计待用户确认后结束。用户拥有最终审片与发布决定。平台结果待发布后的抖音数据验证。

全套回归共 657 项，649 项通过、8 项跳过。保留工作区的旧缓存，运行时用现有参数为本轮分配 10 GiB 工作区限额。涉及默认 2 GiB 限额的 3 个测试在默认环境单独运行并通过。专项回归 58 项全通过。

## 成片核对

使用默认 `produce --episode productions/multi-filament` 完成新片。成片 85.300 秒，1920×1080，30 fps，H.264 / AAC。全部 2,559 帧通过解码与已核证源段对照，六镜共 5,112 个 Blender 半帧求值姿态。最终机械、技术和解码画面状态均为 PASS。声音完整解码，整轨响度 −16.5 LUFS，真峰值 −3.3 dBTP。片长由六个实际观察任务支撑。Neil 发声合成后以实测长度编排，同句细分字幕的字词同步仍待实听；关键时码使用编码抽帧、384 像素宽样张、字幕及 Blender 求值。连续观看、实听、手机实机、独立观众验收与平台表现保持 UNKNOWN。用户审片为 PENDING。 [成片](../../output/multi-filament/3D打印机只有一个喷嘴，怎么自动换色.mp4) · [字幕](../../output/multi-filament/3D打印机只有一个喷嘴，怎么自动换色.srt) · [机械收据](../../output/multi-filament/3D打印机只有一个喷嘴，怎么自动换色.mechanics.json)

成片 SHA-256 为 `e324eaf180bfcb411eaad7aeabc70f6bcd30b2c06ea72ffedb26d62fd7643dc2`。最终输出与 Producer 抽帧检查的高清候选片逐字节一致。发布决定和发表后的同龄流量、留存、互动与涨粉仍由实际运营回执确认。
