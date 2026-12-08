# 结尾完整性复查与修订

## 问题进入生产的阶段

本轮以远端 `52e05c3` 为基线，包含 `6996e02`。能定位到的最早实例是 12 月 3 日三角钢琴基线 `1d214a8`。Research 沿同键复奏追到了单音，Treatment 把最后一段交给右踏板与单弦延音，Blueprint 把抬毡和示意振动排到出点。约 47.13 秒的同输入对照已经回答了开场问题。延音是后续发现，原版最后一句交代了因果，画面直到 66.80 秒结束仍停留在延音状态。剪辑按计划结束了局部解释，整琴演奏结果和止音缺失。钢琴原版、修订版和放映机本轮依据当时绑定 MP4 哈希的解码记录及 Git 中的生产源核对。 [12 月 3 日实际成片复查](grand-piano-narrative-closure-20261203.md)

`808a5fb` 补齐整琴、同键第二击、短乐句和共同止音。新增旁白约 70.06 秒退出，73.90 秒落毡，74.20 秒采样尾音完成，74.60 秒出点。随后 `7f369db` 将结尾要求写入既有契约和各角色指引。要求落实在文字里，正式全片预演回执仍没有从最后一个发现到出点的专门证据区间。Producer 可以完成开头和知识递进观察，技术检查也可以通过，即使尾段仍有互相争夺注意力的语音、动作和音乐。 [钢琴演奏编排](../../productions/grand-piano-action/performance-research.md) · [历史提交](https://github.com/yabby-groups/mechanical-video-next/commit/7f369db)

八音盒和反光片都在 Treatment 中写了结尾。差别在于排入实际时间轴后的声音与画面分工。八音盒把最后一次双音放在出点之前约一秒，双音结束到出点只余九帧。反光片已经拍到结果，却把复述讲到重新亮起之后。正式合成按画面帧数导出，混音按画面截取，V7 在最后至多 0.8 秒淡出，拟音有独立区间。核对 `6996e02`、`52e05c3` 的变更、两条片的实际文件和混音源，现有证据未指向近期统一编码回归。 [正式合成](../../mechanical_video_next/episode.py) · [联合时间轴](../../mechanical_video_next/joint_timeline.py) · [实际文件核验](evidence/ending-completeness-20261208/verification.json)

## 两条修订片

| 作品 | 原成片的结尾 | 修订与实际成片 | 1080p 候选与有声对照 |
| --- | --- | --- | --- |
| 八音盒 | 开场旋律和工作原理在原版已有兑现。末句约 71.35 秒结束，随后确实重奏了同样七个音符事件。第 2260–2281 帧的双音各用 33,600 样本，0.7 秒窗口容纳至归零的完整波形。最后 0.30 秒只余 V7 的尾段，双音衰减与音乐淡出重叠。 | 重奏提前 20 帧，相机在首音前就位，最后两齿同框。末双音播完至出点约 0.97 秒。74.67 秒拨齿后约 0.32 秒结束示意振动，75.33 至 76.30 秒可见稳定状态。末双音的事件窗先于 V7 最后 0.8 秒淡出结束。保留前五镜、六句旁白、V7 音源与 2,290 帧出点。 | [候选](../../output/music-box-cylinder/music-box-cylinder-ending-revision-candidate.mp4) · [1080p A/B](../../output/ending-completeness-20261208/music-box-cylinder-ending-AB.mp4) · [归档 A/B](evidence/ending-completeness-20261208/music-box-cylinder-ending-AB.mp4) · [编码取帧](evidence/ending-completeness-20261208/music-box-cylinder-ending.webp) |
| 自行车反光片 | 末镜已经有同车、同灯的亮暗回亮，知识和因果结果均已出现。原旁白 61.03–73.63 秒复述这段过程，视觉结果出现时仍在听解释。 | 缩短末句，62.83–67.65 秒交代手电固定和侧面变暗。68.2 秒字幕已退出且红片暗，72.4 秒回亮，74.6 秒仍可辨认。让亮暗回亮接过解说。复用六镜、前五句旁白和 V7，出点仍为 2,239 帧。 | [候选](../../output/bike-corner-reflector/bike-corner-reflector-ending-revision-candidate.mp4) · [1080p A/B](../../output/ending-completeness-20261208/bike-corner-reflector-ending-AB.mp4) · [归档 A/B](evidence/ending-completeness-20261208/bike-corner-reflector-ending-AB.mp4) · [编码取帧](evidence/ending-completeness-20261208/bike-corner-reflector-ending.webp) |

八音盒 A/B 从原片 69.00 秒起，B 从对照的 7.333 秒起。反光片 A/B 从原片 60.867 秒起，B 从对照的 13.767 秒起。两条 1080p 候选与有声对照均完整解码。Git 中的 960×540 对照与本地 1080p 对照逐段时长一致，AAC 码流哈希相同。A 使用原候选，原片和生产缓存保留。八音盒末双音在编码 AAC 中可对齐到源样本，A、B 首 100 ms 拟合相关系数分别为 0.8434、0.8959，后段受 V7 叠加影响。编码信号能核对拨齿起音、时序与衰减成分，音乐句是否具有自然停止感仍需主观听审。 [调度修订](../../productions/music-box-cylinder/treatment-ending.md) · [光学对照修订](../../productions/bike-corner-reflector/treatment-ending.md) · [哈希与实测](evidence/ending-completeness-20261208/verification.json)

## 正常结尾与症状区分

| 作品及证据 | 出点对应的结果 |
| --- | --- |
| 3D 打印架桥原候选，92.50 秒 | 82.6 秒支撑仍在孔内，86.3 秒已分离，92.4 秒能辨识成品孔和旁边取出的支撑。解释、操作和成果相继交付，原样验证。 [原候选](../../output/3d-print-bridging/3d-print-bridging-candidate.mp4) |
| 烤面包机，原候选及 12 月 3 日完整 B | 105.4–108.26 秒的解锁、推升和吐司露出已能辨认。历史 B 在 108.300 秒出点，保留完整结果，剪掉 173 帧的后续复述。 [有声 A/B](../../output/narrative-closure-review/烤面包机-结尾AB-有声.mp4) |
| 洗衣机、轮对原候选 | 洗衣机约 72.3–78.3 秒可见重排后提速。轮对约 56.4–69.3 秒可见刚性轴参照下的通过弯轨。结尾仍有周期运动，既定要观察的结果已出现。 [实际文件核验](evidence/ending-completeness-20261208/verification.json) |
| 打气筒、扭矩扳手、放映机历史结尾 | 打气筒回到轮胎与表盘，成果可辨度弱。扳手约 97.4–98.7 秒卸力回位，原尾音没有独立扳手拟音。放映机约 69.17–69.8 秒完成换格，出点前留在可辨的停片状态。前两条现存有声尾片已解码，放映机依据历史收据。 [时码及历史证据](grand-piano-narrative-closure-20261203.md#历史成片的实际声画对照) |

这批样本中，钢琴的复奏答案早于出点，缺失的是后续延音发现的实际演奏及止音。打气筒有操作语境，难辨的是工作成果。八音盒具备完整音样且拨齿动画确有收束，风险在双音、相机观察和配乐出点过于集中。反光片提供亮暗回亮，末段口播拖进回亮的结果。烤面包机已经交付工作结果，继续复述反而推迟结束。开场问题未回答、旁白未说完或音样硬切均可独立发生，当前两条有声对照中没有对应的确定性证据。 [历史复查](grand-piano-narrative-closure-20261203.md) · [编码版时序与声音核验](evidence/ending-completeness-20261208/verification.json)

## 创作与现有审核

Research、Treatment 和 Blueprint 在开场构思中写入最终要观察的发现或工作结果，再分配实际动作、相机、语音、声音和出点。用同一次正式全片预演生成末段有声片，覆盖本集选择的 `ending_start_frame` 至出点，并绑定整片与尾片哈希。Producer 可在既有 `audience-review.json` 中记录末段时码、证据及覆盖缺口。连续覆盖的声明须覆盖区间，取样画面和客观音轨观察可如实入记录。过场、末帧、音量与技术 PASS 仍各自承担原有用途。audience-review 保持只读，已有回执可继续使用。本轮加的是证据和观察范围。 [制作契约](../production-contract.md) · [Blueprint](../../.agents/skills/director/references/blueprint.md) · [观察验证](../../mechanical_video_next/pacing.py)

测试运行 675 项，667 项通过，8 项跳过。针对性测试覆盖有声尾片导出、源片哈希、连续观察缺口与兼容已有回执。全量测试进程使用 30 GiB 工作目录上限，以容纳既有共享缓存。

## 全新题材验证

《一张卡片怎么让吸盘松开？》经 `produce --next-topic` 查看选题和历史后选定，原创三维场景参考 IKEA TISKEN 的插卡拆卸说明，压差与摩擦用定性示意。开场提出「直接拔很紧，为什么一张卡片能让它松开」，末段先表现卡片挑开杯唇和空气进入，再用手取下完整挂钩。前一晚完成研究和预演，计入上海时间 12 月 9 日的新片。补写排期后首次正式导出因 Treatment 哈希过期被拦下，同步联合时间轴的绑定后重试成功。 [研究](../../productions/suction-hook/research.md) · [Treatment](../../productions/suction-hook/treatment.md)

全片初次预演暴露出玻璃遮挡侧剖、尾镜看不清离壁两处问题。局部调整后用同一正式预演导出 34.70–46.37 秒的有声尾段。正式编码的 39.7 秒可见插卡抬起上沿，41.0 秒可见唇边开口与进气示意，44.0 秒手已握住圆盖，46.3 秒能看到圆盖与玻璃之间的缝隙。末句 39.95 秒结束，余下动作交付取下的结果。正式 1080p 候选共 1,391 帧、46.37 秒，完整解码通过，AAC 与修订预演的音频包哈希相同。六镜的程序化运动评估均通过，整体机械呈现回执为 UNKNOWN。 [1080p 候选](../../output/suction-hook/suction-hook-candidate.mp4) · [有声尾段](../../work/suction-hook/episode/preview/ending-001041-39c8621191461d62.mp4) · [正常出点前的编码取帧](evidence/ending-completeness-20261208/suction-hook-ending.webp) · [预演复查](../../productions/suction-hook/preview-review.json) · [编码核验](evidence/ending-completeness-20261208/verification.json)

连续原速视听、主观听审、独立视频审核和观众完成感在本轮均为 **UNKNOWN**。实际画面抽查、整段解码、音轨分析与观察材料保存在相应的核验记录。
