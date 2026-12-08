# 八音盒展开谱字幕修订

旧版在 36.50 秒用底部字幕「那什么时候响呢？」盖住展开谱上的读线。修订版把展开谱镜头内的五句完整字幕放到木盒下沿，字幕中心位于画面高度的 56.1%。读线从谱面底部扫到末尾同排的两个点时，文字仍留在谱面之外。字幕位置以整句为单位应用，跨切点的句子沿用默认位置。

从仓库根目录运行 `uv run python -m mechanical_video_next produce --episode productions/music-box-cylinder --edit edit-score-subtitle.json`，沿用现有预演观察与正式合成流程。原始剪辑配置和文字修订版成片均保留。完整修订片位于 `output/music-box-cylinder/music-box-cylinder-score-subtitle-revision-candidate.mp4`，有声并排对照位于 `output/score-subtitle-revision-20261208/music-box-score-before-after.mp4`，覆盖原片 35.00–53.60 秒，左旧右新。 [36.50 秒前后对照](evidence/score-subtitle-revision-20261208/music-box-score-36.50.jpg)

正式 MP4 为 1920 × 1080、30 fps、2290 帧。完整解码通过。六个镜头源及其已求值的机械动作、五处切点、六段配音缓存、BGM、AAC 音频包、解码 PCM 和 SRT 均已逐项核对。正式片抽查了展开谱的字幕区间与两侧切点，手机版抽查了 36.50、40.50、45.50 和 48.25 秒。连续观看和实听为 UNKNOWN。 [验证记录](evidence/score-subtitle-revision-20261208/verification.json)

## Remotion 兼容范围

`index.tsx` 的自动镜号、制作页脚、「原理示意」「教学装配」和教学侧栏只出现在显式 `presentation_style: legacy` 的非全画幅模板。`index.tsx`、`visualEntry.tsx` 和 `progressionEntry.tsx` 的自动标题、`fullframe_caption` 及 `scienceLabel` 也都由显式 `legacy` 启用，并沿用各入口原有的渲染条件。`scripts/produce.py` 的账本合成路径默认使用 `natural_science`。正式单集 FFmpeg 路径使用定时字幕和标签，Remotion 路径可使用按时段编排的 `annotations`、`information`、图解及署名。

在旧摄像机研究和修正带脚本中，模型行程并非实测、对照中隐藏轮盘等具体说明改为定时标注。Remotion 三入口分别渲染了默认、`natural_science`、显式 `legacy` 和人工文字对照。默认与 `natural_science` 的解码画面均和空白模板字段的对照逐像素一致，显式兼容模板及人工编排标题、标注和署名均有实际画面差异。
