# Mechanical Video Next

「君哥拆机器」拆开机器，发现那些不可思议的机械设计。

从选题出发，研究值得讲的知识、设计和故事，写成完整文案，再核实入片的型号、结构及动作。按各段知识编排原创三维、二维或分层画面，完成配音、字幕、剪辑和混音。 [制作契约](docs/production-contract.md)

## 日常使用

在本仓说“制作下一部视频”“继续未完成的视频”“查看运营数据”或“进行运营复盘”。默认由当前 Producer 统筹，命令行提供证据和媒体生产，不会自行发帖。切换模型说“切换全 Luna 模式”“切换 Sol 模式”“切换混合模式”或“使用 Astra 处理复杂任务”。[核实实际模型](docs/agent-dispatch-efficiency.md) · [三栏运营](operations/README.md)

新作交付 16:9、1080p30，无片头片尾，120 秒以内，无最低时长。先核核心动作，再看有声全片，最后复核交付文件。发布以实际回执为准。

## 发现和选择下一题

```sh
uv run python -m mechanical_video_next produce --next-topic
uv run python -m mechanical_video_next produce --next-topic '咔嗒式扭矩扳手'
```

第一条命令向当前 Producer 提供纲领、案例、候选、历史比较和运营证据。第二条查询用户点题的相关记录。由当前会话开展知识研究、原创写作与内容判断。 [创作纲领](CREATIVE_MANIFESTO.md) · [创作案例](references/creative-cases.md) · [选题台账](docs/topics/README.md)

在对话里说「选下一题，完成研究和文案后停下」，即可只交付 `productions/<本集目录>/narration.txt` 与 `research.md`。说「沿用这个目录的文案继续制作」即可接着安排画面。说「直接做下一条完整视频」时，Producer 自行确认完整文案的创作价值，再启动制作。 [制作契约](docs/production-contract.md#内容设计)

## 生产一集

安装已锁定的 Python 和 Remotion 依赖。机器需要 Blender、FFmpeg、FFprobe 和现有 Remotion 渲染器使用的 Chrome。新片的 CosyVoice 3.0 使用同一频道配置和实测音频。旧配音配置按其原入口使用。 [配音说明](docs/voice-direction.md)

音视频素材和成品保存在本地。新工作副本按各集配置中的路径准备配乐、拟音和参考画面。Quiet Link 可用 `uv run python -m scripts.generate_starter_music` 在本地生成，历史 Neil 核验需要原批准收据对应的 `audition.wav`。 [配乐说明](docs/audio-direction.md) · [配音说明](docs/voice-direction.md)

```sh
uv sync --locked
npm ci --prefix remotion --no-audit --no-fund
uv run python -m mechanical_video_next produce --episode productions/cable-tie-pawl --preview-shot pawl-contact
uv run python -m mechanical_video_next produce --episode productions/mx-blue-switch --work-dir work/mx-blue-switch
```

青轴示例从白色滑块突跳切入，继续追声源、触点、回位、红轴对比及触发行程。用剪辑 JSON 的 `timeline` 引入联合时间轴。画面切点、逐句配音、机械动作源及拟音各用自己的区间。`creative.discoveries` 放 Research 核证后的结论，结构化 Treatment 决定何时讲哪条新知、它与前后问题的关系及画面变化。单集入口把这些发现落入现有 `pacing`，据此生成预演复看区间。 [内容设计](docs/production-contract.md#内容设计) · [打气筒 Blueprint](productions/floor-pump/blueprint.py)

正式入口在渲染前检查剪辑与机械输入，导出后复核画面流。联合时间轴和固定帧数剪辑的片长均由实际编排决定。历史账本沿用其版本规则。

成片和字幕输出至 `output/<本集目录名>/`。可用 `--work-dir` 指定逐镜头缓存来复用渲染结果，有 `creative` 的新片默认将预演和缓存保存在 `work/<本集目录名>/episode/`，历史剪辑未指定时用临时工作目录。模型、已完成视频与生产缓存按 [配置边界](config/README.md) 保存。CAD 工具可用 `uv sync --extra cad --locked` 安装。

先通过局部动稿看清核心动作及其成因，再运行高清候选。局部动稿用 `--preview-shot ID` 或 `--preview-range START END`，带声音的前缀动稿按需用 `--preview-shots N`。全片动稿加 `--preview-review-material` 可导出原速手机版及逐段观察材料。

## 发布后运营复盘

使用 `uv run --locked python -m mechanical_video_next.feedback --input observations.json --output cohorts.json --cohorts` 汇总真实记录。输入为 JSON 列表，每条代表一个作品在一个平台及一个时刻的快照。使用 `platform`、`account_id`、`video_id`、带时区的 `published_at` 和 `observed_at` 匹配，给 `selection_domain` 写领域和依据。累计快照和同龄窗口分别输出，缺失指标保留空值及样本量。历史记录可只附实际现存的运营证据。本机私有数据保存在仓库外或忽略目录。Producer 从相关复盘选择证据，将其定位、影响和发布验证方式记入本集 `creative.operations`。

```sh
uv run python -m mechanical_video_next import-operations ~/Downloads/douyin-works.csv \
  --observed-at '2026-11-30T11:51:00+08:00' \
  --source 'https://creator.douyin.com/creator-micro/content/manage'
uv run python -m mechanical_video_next produce --next-topic
uv run python -m mechanical_video_next import-operations --topic-id bike-freewheel --excerpt work/experience.json
```

`import-operations` 读取 CSV、XLSX、Markdown 或既有反馈 JSON。填写实际后台采集时间，缺失时省略参数。使用 `--sheet` 选择多工作表中的作品页，`--mapping` JSON 指定非标准字段，`--columns` JSON 数组声明无表头文件已确认的列。未映射原值保存为 `unmapped_fields`。复查 24、72、168 小时窗口及字段样本量。平台 ID 用文本保存。可通过现有反馈 JSON 的 `local_media`、`published_media`、`timeline`、`blueprint` 哈希及 `production_task`、`upload_version`、`creative_strategy` 关联制作。将本集用到的摘要固定在 `creative.operations.experience`，填写 `source`、实验 ID `strategy` 与具体修改 `decision`，并用现有 `shot_ids` 标明镜头。后续通过 `--experiments` 追加实验状态和证据。存储及字段说明见 [内容学习](docs/content-experience.md)。

## 比较动稿并局部换镜

把可识别的产品或使用场景与已核实的现象一起编排。复用原场景和缓存，在低成本动稿里比较对象何时能辨认、问题何时明确、局部结构能否定位和第一项知识何时兑现。根据实际表达选择要预演的镜头数。

```sh
uv run python -m mechanical_video_next produce --episode productions/drawer-slide --edit growth-edit.json --work-dir work/drawer-slide/episode --preview-shots 1
uv run python -m mechanical_video_next opening-analysis "开场动稿.mp4" --clips work/opening --through 12 --phone-preview work/opening --output work/opening/analysis.json
```

备选剪辑 JSON 可指定 `narration`。逐镜可用 `scene` 换 Blender 脚本、`scene_shot` 选用源脚本的镜号、`scene_inputs` 声明影响画面的相对路径依赖。场景接收 `--preview` 时按固定间隔输出低分辨率帧，默认每 5 帧采样，必要时用 `preview_step` 与场景约定匹配。相同工作目录优先复用已有高清镜头，预演的剪辑文件单独写入 `preview/`。省略 `--preview-shots` 时直接渲染成片。

`--preview-shot` 可重复，`--preview-range` 以成片秒数选择与区间相交的整镜。两者使用联合时间轴或逐镜固定 `frames`，输出逐镜 MP4 路径、原片帧区间和可用的缓存状态。最终混音和跨切点连续性看合成候选。局部摄影、灯光或动作修改可为该镜单独指定 `scene`，把仍调用的共享脚本、模型、材质与动画输入全部列入 `scene_inputs`，保留其他镜头原入口。修改共享依赖会使引用镜头重新计算。正式重合成沿用原 `--work-dir`，在备选剪辑中使用单独的 `output` 并省略预演参数。

```sh
uv run python -m mechanical_video_next produce --episode productions/cyclone-dust-separator/v2 --preview-shot filter-result
uv run python -m mechanical_video_next opening-analysis "修订候选.mp4" --range 58 62 --range-clips work/opening
```

观察材料按完整源哈希、流映射和编码参数在指定目录复用。按实际观察范围选择片段或手机版。路径、命中状态和用时见返回报告。

解释镜头可在 `shots[]` 写入 `graphic`，使用现有 Remotion 的 `diagram`、`comparison`、`chart`、`timeline` 或 `data_animation`。动态图的关键帧时间以本镜秒数为基准。联合剪辑按预定的画面区间渲染图解，连续旁白可跨越图解切点。图解按参数、镜长及 Remotion 源文件复用缓存，同时支持 Remotion 和 FFmpeg 剪辑。

联合时间轴以 30 fps 的半开帧区间编排画面和动作。画面 `source_start_frame` 选原速源区间，Blender 镜头用剪辑的 `source_frames` 保留完整动作源，`crop` 可按相同画幅提取局部。逐句 `start_frame` 和 `deadline_frame` 留出语音空间，实测语音采样位置决定字幕区间。跨切点的同一动作通过 `action_views` 保持动作时钟，换源相机时核对重叠源帧的共同机械通道。需要拟音时用 `sounds` 绑定动作、可见事件和独立求值的状态变化。将作用于完整源动作的核证规则放在 `source_events`，保留原来的事件顺序和保持时长。

局部剪辑可为单镜指定 `picture` 的 `path`、`sha256` 和可选 `start_frame`。路径相对本集目录，按原速截取 1080p30 源画面，可引用已有三维镜头、SVG 动画的导出视频或分层动画。用 `uv run python scripts/layered.py PROGRAM OUTPUT` 导出分层源，节目配置填写 `mechanical_role: "support"`。随本集保留了该镜头的 Blender 场景源时，可以用 `"fallback_to_scene": true` 在原速缓存缺失时重渲染。可选 `frames` 固定画面长度，保留足够的实测语音时长与尾部留白。`"composition": "ffmpeg"` 使用同一时间轴合成字幕、部件标注和实测配音。

`opening-analysis` 绑定 MP4 SHA-256，定位默认音轨和字幕流，导出 2、5、10 秒及 `--through` 指定区间。`--phone-preview` 另存全长 384 像素宽的原速 MP4，保留默认音轨和已有字幕，报告记录预览分辨率和文件哈希。高清制作前用它检查主体、接触、状态对照和字幕。用 `--sha256` 核对版本，用 `--review` 导入同一 MP4 的带时码观察。用 `opening_context` 记录跨窗的实看片段。各问题填 `"UNKNOWN"` 或带 `observation`、`status`、`coverage`、`time_range` 的观察。可用 `sampled_picture`、`continuous_picture`、`continuous_av`、`listening` 和手机尺寸的 `phone_sampled_picture`、`phone_continuous_picture` 标注相应覆盖。首段旁白用实际听审，动作观察时间与因果次序用连续看片。确认要修的问题填 `ISSUE` 和 `next_step`，进入原有 Producer 问题复查。其他有据观察用 `OBSERVED`。手动 `audience-review` 检查实际开场语境、前段知识、潜在互动及整片兑现。旧账本的 `python -m mechanical_video_next.growth_report` 可引用与该版本绑定的 `opening-review*.json`。 [活动扳手与摆头削皮器的画面验证](docs/productions/visual-expression-validation-20261126.md)

在 `knowledge_progression.evidence` 记录原片时间区间和可见依据。`opportunities` 用 `kind`、证据下标 `evidence` 和 `reason` 记录潜在赞、评、藏、分享和关注。`takeaways` 沿用证据下标和理由，可记录获得感 `gain`、惊喜感 `surprise`、表达力 `expression`、感染力 `resonance`、后段发现 `later_discovery`、删减 `over_trimmed`、无效延长 `padding` 和正式时长 `formal_duration_fit`。原有知识、实用、丰富度、总结、系列和收藏字段仍可用，缺少依据时写 `UNKNOWN`。 [发布后复盘模板](docs/douyin-post-review.md) · [滑轨和滚轮回归](docs/productions/audience-growth-regression.md) · [水龙头开场回归](docs/productions/faucet-opening-retention-regression.md)

## 频道配音

Episode 和 Blueprint 默认通过同一 CosyVoice 3.0 频道配置生成完整旁白。相邻的相关讲解共享录音，SenseVoiceSmall 检查明确异常并定位字幕，剪辑使用实录时间轴。重剪可复用录音缓存。历史逐句配音、绑定原音频的字幕和 Neil 音轨可沿用原入口核证和维修。 [正式配音](docs/voice-direction.md)

## 恢复已有账本任务

```sh
uv run python -m mechanical_video_next produce --resume output/tasks/TASK
uv run python -m mechanical_video_next status output/tasks/TASK
```

已有账本和本地材料按 [历史制作契约](docs/history/production-contract-20261124.md) 恢复。历史阶段及底层工具仍服务于这些任务。

## 许可证

本项目新 Python 和 TypeScript 为 GPL-3.0-or-later，原创教学内容为 CC0-1.0。上游及外部资产采用各自的许可证。EAS 来源见 `blender/vendor/SOURCES.json`，Remotion 许可见 `remotion/UPSTREAM-LICENSE.md`。
