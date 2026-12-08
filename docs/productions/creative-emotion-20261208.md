# 情绪体验与艺术感染力专项 · 双片创作验证

2026 年 12 月 8 日以项目正式入口制作了八音盒和自行车尾部反光片。前者让观众先听一段原创旋律，再循着声音寻找凸点，最后用已经获得的知识回听同一段旋律。后者让观众先看到变暗的尾片，随后固定灯和入射方向做换件实验，最后回到原来那辆车，用站位重现亮暗。两片分别安排了聆听留白和可重复的视觉对照。

## 创作诊断与研究

查重覆盖 84 个历史台账条目，正式入口比较了 21 个候选。八音盒与已有双声道唱片同属信息记录，新增的是离散的音高选择和节奏，另比较了擒纵与 Selectric 字球。反光片与已有灯塔、自行车飞轮比较，新增的是正交三面怎样把光送回，以及观察者站在哪儿才能接到光。采用自建教学模型，两题的直接市场需求量 UNKNOWN。 [八音盒选题决定](../../productions/music-box-cylinder/topic-selection.json) · [反光片选题决定](../../productions/bike-corner-reflector/topic-selection.json) · [选题台账](../topics/README.md)

历史实际视频给出的改进问题各有位置。剪式千斤顶的双机对照能把「低位每圈抬得更多」变成可观察的发现，首次完整比较在约 23 秒。石英钟从历史和共振转到电路时，约 20–53 秒难维持同一个计时参照，结尾的两表盘重新建立可比较状态。前者涉及发现出现的顺序，后者涉及中段换尺度时怎样维持参照。CoreXY 与少量高传播样本用于提出可检验假设。账号数据采用本地同龄资料，既有样本中播放与归因关注的排序有差异，具体创作手法造成多少差异 UNKNOWN。 [历史实际画面与局限](audience-review-20261208.md#同一媒体的旧版和新版判断)

- **实验与材料。** Vincent Tjeng 约 24 万观看、核对时 48 订阅的玻璃短片，用固定视角让尾端和碎裂起点可辨。相近题材里，Chris VanDerschaaf 的更高标称帧率对照约 787 观看。Smarter Every Day 的长片则保留手和护目镜，给破碎的范围一个现实参照。采用其中的观察方法，把反光片换件的光源锁在同一个位置。玻璃作品的发布时粉丝数和传播差异成因 UNKNOWN。 [实际时码与原页](../../references/creative-cases.md#外部作品对照--玻璃的裂纹与洗衣机的震动)
- **生活设备。** GE 在真实舷窗上给偏载定位，约 44 万观看。Whirlpool 的相近症状讲解约 1.6 万观看，观察到的画面保留讲解者和整机，按原因排查。两条作品给同一个症状安排了不同的观看任务。反光片采用让环境先交代用途，再改变单一条件的办法。The Efficient Engineer 振动课的实画仍为 UNKNOWN。 [原片与观察覆盖](../../references/creative-cases.md#外部作品对照--玻璃的裂纹与洗衣机的震动)
- **机械与声音。** engineerguy 先给手持机芯尺度，再让齿的振动在桌缘看得见，随后同一滚筒接入传动。八音盒从同一听觉事件跨到齿、展开谱和调速，自己编写音列并重复播放。Branch Education 则用气隙、磁区和赛道参照解释隐蔽尺度，供反光片的阵列到单元转段参考。上述研究按记录时码读图，连续原速观看和实际听审均为 UNKNOWN。 [八音盒原作观察](../../references/creative-cases.md#八音盒--从手中机芯到可观察的振动) · [硬盘原作观察](../../references/creative-cases.md#机械硬盘)
- **中文平台需求。** B 站同题玻璃长片约 39.2 万播放。抖音公开搜索出现对承重和玻璃细尾的疑问。两处资料分别提供可核计数和问题线索。相关作品的同龄分发、实际转粉和官方推荐 UNKNOWN。 [原页及覆盖范围](../../references/creative-cases.md#外部作品对照--玻璃的裂纹与洗衣机的震动)

## 纲领与现有生产能力

纲领第九节逐段纳入授权正文，原十五节完整保留并顺延编号，使命、视觉和运营反馈各增加一句衔接。Producer 已能把选题比较、事实依据、创作意图和实际预演回填到 Treatment 及联合时间轴。Director 已能为灯源位置、展开谱、声画切点安排可见证据。两集落实了这三处取舍。voice-director 已支持逐句表演、独立语音槽和真实动作锚点，两片实际都用 CosyVoice 3.0，八音盒把开头和结尾的旋律留给拟音，反光片把较长的旁白留给光路。 [创作纲领](../../CREATIVE_MANIFESTO.md) · [制作契约](../production-contract.md) · [Director](../../.agents/skills/director/SKILL.md) · [voice-director](../../.agents/skills/voice-director/SKILL.md)

现有 audience-review 已覆盖首次兑现后的新发现、文案与视听共同作用、可转述内容和关注理由。调用仍需显式授权，审核保持只读，建议上限三项，Producer 在制作入口落实改动。该 Skill 的实际应用见下方两集记录。 [audience-review](../../.agents/skills/audience-review/SKILL.md) · [调用配置](../../.agents/skills/audience-review/agents/openai.yaml)

## 八音盒怎样把旋律刻进滚筒

先呈现装有黄铜滚筒的木盒，再从一颗凸点追到钢齿、音高、展开谱和风叶调速。旋律的七次拨动写入同一事件表，原创建模与五个自合成音样由这组事件连接，末尾重新播放片头音列。木盒、毛毡、黄铜和蓝灰钢梳给不同景别连续的参照。机芯为五齿教学布局，形变放大，调速传动为定性示意。 [选题](../../productions/music-box-cylinder/topic-selection.json) · [研究](../../productions/music-box-cylinder/research.md) · [文案](../../productions/music-box-cylinder/narration.txt) · [Treatment](../../productions/music-box-cylinder/treatment.md) · [时间轴](../../productions/music-box-cylinder/timeline.json) · [声音导演](../../productions/music-box-cylinder/voice_direction.json)

第一次修订针对手机构图。旧版手机画面在约 35.5–53 秒丢掉谱板底部，修订版改成更高的俯视，读线和整块谱板与滚筒同框。35.65、44、51、52.9 秒均复查，约 53 秒切风叶。并排对照左旧右新，音轨取修订版，SHA-256 为 `d386605a258c7085ab201718d0049b4d28490ad59334d52850fd51ff2afd910a`。旧版复查记录绑定手机版文件，母片文件哈希以 `a2d17f0fd466cc25` 开头。 [展开谱有声前后对照](evidence/creative-emotion-20261208/music-box-score-comparison.mp4)

第二次修订将拨齿镜移到侧面。17.10 秒凸点尚未到达，17.43 秒从齿尖旁露出，17.56 和 17.65 秒可分别辨认凸点及提亮的齿尖。11.83→11.87 秒从整机切入齿尖，23.23→23.27 秒返回整排钢齿。最新版有声预演 SHA-256 为 `27a1daffd3b8503e8126621213a6577f3a4d84a2d40fc43d056a07699ebaa63b`。拨齿对照采用左旧右新及新版音轨，SHA-256 为 `4561c3fb204be3cbc99ccaa4ee6af5d69613ce64ccc19d332fa7180f80de9bda`。 [有声预演](../../output/music-box-cylinder/music-box-cylinder-preview-6.mp4) · [预演复查](../../productions/music-box-cylinder/preview-review.json) · [拨齿有声前后对照](evidence/creative-emotion-20261208/music-box-pluck-comparison.mp4)

这条片最容易转述的发现是凸点拨哪根齿决定音高，凸点转到齿尖的先后决定发声时机。观众先接触一个具体的声音事件，后面可以带着刚学到的办法去找同时响的两点。约 0.33 秒开始编排的旋律在约 72.30 秒重奏，给愿意再听一遍的人一个新任务。发条与风叶补足旋律为何能以较稳定的速度播放。可持续关注的内容是用类似办法拆解日常设备里的声音。以上为创作判断，音色和实际情绪感受 UNKNOWN。 [本集时间轴](../../productions/music-box-cylinder/timeline.json)

## 自行车尾片为什么把光送回灯边

从夜路亮暗进入桌面换件实验，再从成排微棱镜推进单个三面反射模型。蓝色来光、镜面暖色出射和红色回程给路线上色，最后使用同一辆车回到观察位置。车体、壳件、棱镜和两套环境原创建模。空心三面放大解释几何，实际塑料反光片由棱镜阵列实现，亮度和回归光束扩展均定性示意。 [选题](../../productions/bike-corner-reflector/topic-selection.json) · [研究](../../productions/bike-corner-reflector/research.md) · [文案](../../productions/bike-corner-reflector/narration.txt) · [Treatment](../../productions/bike-corner-reflector/treatment.md) · [时间轴](../../productions/bike-corner-reflector/timeline.json) · [声音导演](../../productions/bike-corner-reflector/voice_direction.json)

第一次修订针对结尾站位。60–74.5 秒的旧末镜在约 69 秒说走到侧面时反光片变亮。修订后约 63、66.5、69、72 秒依次为亮、亮、暗、亮，暗斑与走到侧面的字幕对应。并排对照左旧右新，音轨取修订版，SHA-256 为 `1f78703bac4d2d4d2b95425a26bbed39885e6561c8d629ee8edd0e3d703816b3`。 [站位有声前后对照](evidence/creative-emotion-20261208/bike-reflector-return-comparison.mp4)

第二次修订将三个实际计算交点按光路顺序编号。38、39.6、41.1 秒分别可见三处折向，44.7 秒可区分蓝色来光和暖色回程。33.53→33.57 秒由阵列里标出的单元切入三面，48.63→48.67 秒切回灯和观察位置。384×216 取帧保留了这些细节。最新版有声预演 SHA-256 为 `01f849ae9d6d11359bad01dd619b4a9151f40a864be5217e679e826b7c047f35`。三反射对照采用左旧右新及新版音轨，SHA-256 为 `b0ca28ce6284aece095f8830f3b7c923e837cb2131e9ba98250042232808550c`。 [有声预演](../../output/bike-corner-reflector/bike-corner-reflector-preview-6.mp4) · [预演复查](../../productions/bike-corner-reflector/preview-review.json) · [三反射有声前后对照](evidence/creative-emotion-20261208/bike-corner-reflection-comparison.mp4)

这条片可转述的发现是光在三个两两垂直的面上各折一次后，向原来那边返回。从桌上同灯换件得到第一层解释，站回灯旁和走到侧面提供能在生活中复想的最后一层。把亮暗与自己夜骑或驾车时见过的现象对应起来，可能是转发理由。可持续关注的内容是用一个条件可控的实验追问其他交通装置。实际观众反应 UNKNOWN。

## 1080p 候选成片复查

- **八音盒，76.33 秒。** 实际高清帧保留了片头整盒、拨齿与两侧切点、30–32 秒的长短齿、展开谱和移动读线、55.8 与 61.4 秒的齿轮与风叶，以及 72.4 与 75.33 秒回到片头机位后提亮的钢齿。35.65–52.9 秒手机抽样中可辨认完整谱板。成片 SHA-256 为 `170c0ebbbaad51757a6277cc9ec12243da5bb04071b377cc352f7142e74dc233`，2290 帧，−17.38 LUFS，−3.13 dBTP。 [候选 MP4](../../output/music-box-cylinder/music-box-cylinder-candidate.mp4) · [观众体验回执](../../output/music-box-cylinder/music-box-cylinder-candidate.audience.json) · [机械与技术回执](../../output/music-box-cylinder/music-box-cylinder-candidate.mechanics.json)
- **自行车尾片，74.63 秒。** 实际高清帧在 1、2、5 秒保留了尾片与整车的位置关系，14.5、18.5 秒可比较同灯换件，26.5 秒可定位阵列中的放大单元。三次折向、两侧切点和 63、66.5、69、72 秒的亮亮暗亮均用实际编码帧复查，53 秒可见光束示意。成片 SHA-256 为 `af701677e03284a6bcc54356af62f44d38fbe12850c5d1080b3340c337e22437`，2239 帧，−16.76 LUFS，−3.21 dBTP。 [候选 MP4](../../output/bike-corner-reflector/bike-corner-reflector-candidate.mp4) · [观众体验回执](../../output/bike-corner-reflector/bike-corner-reflector-candidate.audience.json) · [机械与技术回执](../../output/bike-corner-reflector/bike-corner-reflector-candidate.mechanics.json)

两片均为 1920×1080、30 fps、H.264 视频与 48 kHz 双声道 AAC。完整音画解码和编码画面检查通过，各片六个 Blender 运动求值区间通过，程序回执没有发现项。机械呈现及总体机械审核仍为 `UNKNOWN`。八音盒的钢齿形变放大，真实齿尖受力与接触的物理求解缺证。反光片的三面几何用计算交点表示，实际产品的亮度与回归光束范围为定性示意。

观众体验回执已绑定两条候选 MP4 的 SHA-256，并记录两轮修复。复查覆盖实际编码画面抽样、相邻切点、手机抽样、字幕时间轴及实际音轨的技术测量。连续原速观看、主观听审、独立验收及真实观众反应均为 `UNKNOWN`。

## 复现与发布后验证

```sh
uv run python -m mechanical_video_next produce --episode productions/music-box-cylinder --work-dir work/music-box-cylinder/episode
uv run python -m mechanical_video_next produce --episode productions/bike-corner-reflector --work-dir work/bike-corner-reflector/episode
```

正式单集入口使用项目的 Blender、CosyVoice 3.0 与 FFmpeg 合成路径，反光片复用八音盒目录里的摄影棚帮助函数。CosyVoice 3.0 使用 eSpeak NG 合成声作声音参考，配乐采用已登记使用权的频道 V7。仓库收录两集生产源、八音盒原创音样和四段有声对照，完整候选片、预演与原始审核回执保存在本地 `output/`。 [正式声音及参考来源](../voice-direction.md) · [V7 权利依据](../junge-theme-v7-rights.md)

两片待获得发布授权。收到真实发布回执后登记平台、作品 ID、发布时间、包装及上传 MP4 哈希，在约 24、72、168 小时记录实际龄期。抖音查看播放和非粉触达、分享、收藏、绝对及千播归因关注，同日与同期按账号口径记录实际净增。小红书沿自身指标和归因时间回采。比较同平台相近龄期与形式的作品，保留反例。10 万播放及以上用来观察阶段性传播突破，归因关注和账号净增用于验证增长。 [现有抖音复盘模板](../douyin-post-review.md)

- **八音盒。** 看真实评论是否提到能从拨齿、点阵或并发音理解旋律，是否有人描述重听或用自己的话转述。分享和收藏用于结合评论检验这段声画观察的价值。
- **反光片。** 看实际讨论是否源于夜骑时同一反光片的亮暗经历，是否有人能转述灯源和观察者的位置，或指出三次反射的疑问。结合分享、绝对归因关注及千播归因关注观察生活对照带来的后续兴趣。

用现有 `feedback`、`content_experience` 和 `import-operations` 关联同一版媒体、时码、同龄数据及评论原文。可核对的假设、反例与改动依据回写后续 Treatment 和联合时间轴。平台实际感受、分享和增长当前均为 UNKNOWN。
