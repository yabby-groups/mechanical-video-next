# 一个越拉越紧的指套，怎么帮电工拉电缆

2026-12-11 · 原创三维科普 · 72.233 秒 · 1920×1080 · 30 fps

正式选题入口从牵引网套、手动变速箱同步器和锁式线迹中选定本集，`decision_needs_review=false`。前者能用可见的两个相反操作解释收紧与松开，再借同一张网把手指的束缚连到电工牵引电缆的需求。台账以完成候选片登记，平台表现待观察。 [完整文案](../../productions/braided-cable-grip/narration.txt) · [Treatment](../../productions/braided-cable-grip/treatment.md) · [结构与依据](../../productions/braided-cable-grip/research.md)

- [1080p 候选成片](../../output/braided-cable-grip/一个越拉越紧的指套，怎么帮电工拉电缆-candidate.mp4) · [字幕 SRT](../../output/braided-cable-grip/一个越拉越紧的指套，怎么帮电工拉电缆-candidate.srt)
- [全程有声预演](../../output/braided-cable-grip/review/full-audiovisual-preview.mp4)，同版 720p 复看副本
- [配音设计](../../productions/braided-cable-grip/voice_direction.json) · [联合时间轴](../../productions/braided-cable-grip/timeline.json) · [交付指纹与配音时点](../../productions/braided-cable-grip/delivery.json) · [逐镜机械检查](../../output/braided-cable-grip/一个越拉越紧的指套，怎么帮电工拉电缆-candidate.mechanics.json)

七段实配使用 Fun-CosyVoice3-0.5B-2512，配乐用频道 V7。候选共 2,167 帧，AAC 48 kHz 双声道，全片解码通过。混音电平约 −16.58 LUFS、−2.78 dBTP。末句约 71.2 秒退出。

候选在约 4/9 秒观察网套收紧，17–21.4 秒见网格鼓起、指尖退出，24/29/33 秒核对菱形纵横变化，48/54.5/61 秒依次复看套入、收紧和同向牵引。65/72 秒检查结尾对照。手指、织网、牵引环和缆皮为定性教学模型。末镜约 9.63 秒近静止，“勾住”的措辞可能被理解成钩挂，上一句已交代摩擦传力。技术与画面解码 PASS。原速连续观看、主观听审、整体机械审阅、独立验收及观众理解均为 UNKNOWN。

## 局部修订

牵引环受拉后，编织网延伸并向内收紧，网与缆皮沿包覆区的摩擦使电缆跟着移动。旁白改为「牵引环一拉，整段网就向里收，压紧这一圈缆皮。网和缆皮之间的摩擦，把拉力传给电缆。」只重配末两段，沿用原版前五段 PCM 与逐镜素材。同用 CosyVoice 3.0 与 V7 混音。 [修订片](../../output/braided-cable-grip/local-revision/编织牵引网套-局部修订-1080p.mp4) · [实际完整文案](../../productions/braided-cable-grip/local-revision/narration.txt) · [剪辑与配音时点](../../productions/braided-cable-grip/local-revision/revision.json)

约 58.8 至 62.4 秒的间隔内仍可看见电缆和网同向移动。第 1875 帧（62.50 秒）切回首镜原始第 128 帧起的指套动作，第 1958 帧（65.27 秒）切回原末镜开头的电缆。末句在 66.39 秒退出，以约 0.77 秒收尾。修订片 2,015 帧、67.167 秒，比原片短 5.067 秒。复查 58.8、62.5、64.0、65.3 秒及 58.7 秒起每半秒的动作帧，检查切换和移动。全片解码通过，1920×1080、30 fps、AAC 48 kHz 双声道，−16.7 LUFS、约 −2.8 dBTP。原版与修订版 SHA-256 分别为 `d5867e9fc69a44d2d230ac3af20385d03aca6c4e3a1362b1dd41866594088651` 和 `6b277788a2d9cc85e7e7c0467dde9df15433ba7c6d81518ba55a3bd011fdb1f6`。结尾主观听感与观众理解为 UNKNOWN。

## 12 月 12 日画质优化

以 67 秒修订片为基准。原片在 4.50 秒的手指和台面阴影、54.50 秒的钢丝下方有可见颗粒，柔亮的缆皮反光也降低了钢丝轮廓的辨识度。七个三维镜头沿用原机位与动作，EEVEE 渲染采样从 4 提到 8，增加阴影采样，由主灯投影。加深蓝色台面，拉开橙色和浅色织线的明度，压低缆皮反光。逐帧以 PNG 写出再合成字幕，沿用修订版剪辑时点。 [画质优化 MP4](../../output/braided-cable-grip/local-revision/编织牵引网套-画质优化-1080p.mp4) · [五组同帧细节](../../output/braided-cable-grip/local-revision/编织牵引网套-画质同帧对比.png) · [重渲场景](../../productions/braided-cable-grip/local-revision/quality_scene.py)

成片为 1920×1080、30 fps、2,015 帧、67.167 秒，H.264 与 AAC 完整解码通过。3,150 个 AAC 音频包的内容与时点逐包相同，25 条字幕和 1 条部件标注的显示帧核对通过。抽查 38 帧，覆盖七个三维镜头、七处剪辑切点两侧及最终出点。32.63 秒附近，字幕与菱形下端短暂重叠，沿用修订版的字幕位置。原速连续观看和主观听审仍待复核。成片 SHA-256 为 `9ef1c2a80b999a24fd094b559323847c5d2012190144ae37e18c1430961a78e8`。 [技术核验](../../work/braided-cable-grip/quality/verification.json) · [画面与字幕核验](../../work/braided-cable-grip/quality/picture-check.json)
