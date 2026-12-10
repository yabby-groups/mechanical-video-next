# AIWriteX 公开源码研究 · 2026-12-10

本次完整克隆并核对公开提交 `073223a6c046ca8e2d5421986f8fafdaf29f59e5`。主要调用经 `crew_main`、`core/unified_workflow`、`tools` 和 `creative`，配置在 `config`，Web、发布、模板和测试另有入口。商业稳定版的安装和授权测试为 UNKNOWN。 [源码树](https://github.com/iniwap/AIWriteX/tree/073223a6c046ca8e2d5421986f8fafdaf29f59e5)

## 公开链路与核验范围

| 能力 | 查到的实现 | 实测或证据边界 |
| --- | --- | --- |
| 热榜 | 首选知微 JSON。微博、抖音、B站、知乎可转 TopHub 首页 HTML。小红书有知微映射、无 TopHub 映射。最后用 VVHAN 聚合接口按平台显示名查找。抓取的是聚合服务，源平台实时性随上游而定 | 官方 `tests/test_hotnews.py` 是一条微博取题脚本。隔离环境首次导入缺 Pillow，记 FAIL。补齐最小依赖后实跑输出「京东年度金榜」，PASS 只覆盖从请求到输出的当次路径。上游究竟命中哪一个 UNKNOWN |
| 雷达、RSS、提前发现 | `get_zhiwei_hotnews` 使用实时排序参数并读单次列表。公开选择链路无跨时点存储、主题归并、速度或预测计算。无 RSS 输入通向该链路 | README 宣称 2–6 小时预警、12 小时黑马与趋势、RSS；公开提交没有得到可运行对应部件。商业版入口可确认，功能归属和预测命中率 UNKNOWN |
| 选题与蓝海 | `crew_main` 接收用户题或热点题，基础工作流把话题、平台、参考 URL 和占比传入内容生成。`search_template` 有网页标题、日期和正文清理。配置有 AIForge 搜索项 | 源码支持从题词向内容生成传递参考信息。未核到可执行的蓝海竞争测量、低粉高传播检测、跨领域需求对照。README 的多维蓝海能力与商业版细节 UNKNOWN |
| 文案武库与专家赛道 | `creative/dimensional_engine.py` 读取配置中的维度与权重，选择组合、把强度转成指令、将维度描述加入创意处理。`core/content_generation.py` 按配置组 CrewAI Agent 和 Task | 可检查基础生成、变换和样式指令。README 宣称的 24 场景、拆解回库、专家讲堂及其实际调用未在公开链路核到。实际模型输出、用户偏好和传播提升 UNKNOWN |
| 素材与学习 | 完整克隆的 `knowledge/templates/` 跟踪 35 个 HTML，覆盖科技数码、新闻时事等分类。`utils/path_manager.py` 枚举类别和文件，`core/unified_workflow.py` 受格式化配置控制。另有网页正文提取、文章管理和结构化日志 | 这些 HTML 保存排版参考。观众反馈驱动的语义检索、候选发现和经验迭代在本提交 UNKNOWN。文章生成、发布、实际阅读与分享各有独立观测 |
| 微信图文 | FastAPI 的 `generate` 调用工作流。`unified_workflow` 生成 Markdown、创意变换、模板或设计格式化、保存、按开关发布。WeChat publisher 处理 access token、素材、草稿、发布提交与查询。API 有稿件与发布记录 | 源码形态可确认，付费模型、图像接口、实际排版、微信发布及读数采集未执行，UNKNOWN。发布记录没有提供推荐、分享与关注的效果闭环 |

`pyproject.toml` 声明 Python 3.10–3.12 与 CrewAI `>=0.102.0,<1.0.0`。运行还涉及 FastAPI、requests、BeautifulSoup、PyYAML、Pillow 和模型配置。`tests/` 有热榜和 AIForge 搜索示例，本轮实跑无需账号的热榜。图文保存与发布所需模型、凭证及账号读数仍为 UNKNOWN。 [依赖](https://github.com/iniwap/AIWriteX/blob/073223a6c046ca8e2d5421986f8fafdaf29f59e5/requirements.txt) · [入口与配置](https://github.com/iniwap/AIWriteX/tree/073223a6c046ca8e2d5421986f8fafdaf29f59e5/src/ai_write_x)

## 热榜数据在取题时怎样变化

- 知微行含 `name`、`rank`、`lastCount`、`url`。HTTP/解析异常返回空值供回退，公开选择函数不返回错误、来源、URL、原热度和排名。知微与 TopHub 的分支先截前 N 行再滤空名。上游非空却全是空名时直接得到空结果，即使下游可用也未尝试。VVHAN 命中依赖平台名称和标题字段。
- 以返回顺序从一开始，赋权 `1/(i+1)^2`。十条合格标题时，第一项被抽中约 64.5%。真实 rank、增速和跨平台一致性都未进入计算。没有同义词聚类、重复标题剔除或跨平台窗口对齐。
- 空结果回到「历史上的今天」。这个文案在输出端与一个正常话题一样，告警通过日志旁路。它无法为我们保留可追踪的需求证据。 [hotnews.py](https://github.com/iniwap/AIWriteX/blob/073223a6c046ca8e2d5421986f8fafdaf29f59e5/src/ai_write_x/tools/hotnews.py)

## 工程取舍与授权

复用本项目已有的多源输入、带原始时间与口径的信号、内容哈希、同龄作品和 Producer 判断。一次榜单只能提供调查入口。同源连续观测可以整理名次或可比指标的变化。发布时粉丝未知时只写采集时的规模。竞品参考只提炼可观察的表达手法，进入原创 Treatment 和实际画面对照。未验证的预测、通用文案与情绪参数、模板改写、模型评价、自我学习和框架移植均没有纳入本轮实施。图文使用 science-media-ops 已有的授权发布与编辑路径，共享来源和素材。

根 LICENSE 是 Apache 2.0 正文，同时存在 NOTICE 1.2、`docs/license.txt` 1.1、源文件附加声明和 README 的限制口径。NOTICE 涉及附版权信息、个人盈利、分发与对第三方服务，文档另列专属版条款，`hotnews.py` 文件头禁止单独使用、传播或部署。项目本轮提交为独立修改，只采用公开可验证的设计思路。 [LICENSE](https://github.com/iniwap/AIWriteX/blob/073223a6c046ca8e2d5421986f8fafdaf29f59e5/LICENSE) · [NOTICE](https://github.com/iniwap/AIWriteX/blob/073223a6c046ca8e2d5421986f8fafdaf29f59e5/NOTICE) · [附加授权文本](https://github.com/iniwap/AIWriteX/blob/073223a6c046ca8e2d5421986f8fafdaf29f59e5/docs/license.txt)
