# Mechanical Video Next

「君哥拆机器」可独立交付完整原创文案，也可完成整集制作。开始创作前完整读取 [创作纲领](CREATIVE_MANIFESTO.md)。修改纲领须经用户明确授权。结合 [参考案例](references/creative-cases.md) 学习知识联系、内容组织和艺术表达。当前会话负责选题到交付。

频道以真实机械、机器、设备、工具及有工程设计价值的产品为创作核心。沿具体机器的问题和设计自然延伸到科学、历史、制造与人类需求。开放选题先结合最新运营记录比较若干原创角度，判断普通观众能学到什么、愿意听下去和转述的理由，以及老观众为什么会想看下一条。按 [选题台账](docs/topics/README.md) 执行现阶段回归实验，平台流行内容用于发现问题和学习表达。

开放题从 `produce --next-topic` 和 [选题台账](docs/topics/README.md) 开始。Producer 先完成知识研究、完整旁白和内容判断，再进入视频制作。只要求内容时交付同集目录的文案和研究后停止，接到续制请求后沿用该稿。用联合时间轴分别编排镜头、旁白、机械动作和声音。原创新片以三维为主，按表达需要使用二维和 2.5D。用 CosyVoice 3.0 和 V7 交付 1080p 横屏成片及完整文案。新片沿用 [制作契约](docs/production-contract.md)，恢复已有账本任务查阅其 [历史制作契约](docs/history/production-contract-20261124.md)。

抖音主运营、小红书辅助分发，使用同一选题和原创成片，各自优化发布包装。以吸粉为主要目标，用同龄归因关注、账号净增及相关分层指标复盘。

核实片中实际出现的机械结构、动作、科学主张和素材许可。复查实际成片并说明视听覆盖。已生成的视频、模型、资产和用户修改须保留。只清理确认可再生的本次中间文件。

已制作作品按用户任务进入评审、局部修复或项目开发。评审按实际版本只读进行，观众审核须显式调用。局部修复从指定镜头或时段及必要的相邻影响出发，通过原 Producer 预演及合成。项目开发按请求修工具，用已有作品验证。任务边界和止损按制作契约执行。

Python 使用 `uv run`，CAD 使用 `uv run --extra cad`，Blender 使用嵌入式 Python 和已有 `work/production.lock` 串行运行。用 `mechanical_video_next.qa_images` 按需抽取画面。

## CodeGraph

结构问题优先使用已配置的 CodeGraph，字面文本使用 rg。索引缺失时按工作区的 CodeGraph 操作说明处理。

## ego-browser

先阅读其 Skill。运行 `/Users/lmj/.local/bin/ego-browser`，JavaScript 使用 `nodejs -e`。浏览器命令保持现有沙箱配置，直接运行对应程序。
