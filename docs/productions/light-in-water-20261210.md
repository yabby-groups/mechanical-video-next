# 《关掉这股水，光会照到哪里》制作与核验 · 2026-12-10

从水流导光、毛细上升和涡流制动三个候选中选水流导光。两处光点给开场一个可以自己核对的结果，全反射解释它们为什么交换，纤芯和包层给「玻璃里的另一层玻璃」第二个发现。用缓弯和急弯保持同一光源条件，进入实际使用问题。结尾恢复水流，回看原实验的两处光点。同题中文平台需求、独立观众及转述效果为 UNKNOWN。 [候选批次](../../productions/light-in-water/discovery-receipt.json) · [Producer 决定](../../productions/light-in-water/account-evidence.json) · [Treatment](../../productions/light-in-water/treatment.md) · [配音全文](../../productions/light-in-water/narration.txt)

## 本地成片

| 版本 | 技术规格 | MP4 的 SHA-256 |
| --- | --- | --- |
| [1080p 候选](../../output/light-in-water/关掉这股水，光会照到哪里-candidate.mp4) | 1920×1080，30 fps，84.300 秒，2,529 帧 | `9850cc3e2222b632024c6c728d4c0abe10b793ad97c9b38405f7308ce729c54d` |
| [全长有声预演](../../output/light-in-water/关掉这股水，光会照到哪里-preview-7.mp4) | 960×540，30 fps，84.300 秒，2,529 帧 | `287325ef929621e761ad2fb948779c5fc0024ac56c11da90726d9466b98ca29b` |

两版由 `produce --episode productions/light-in-water` 渲染，预演另传 `--preview-shots 7`。两版使用完全一致的 AAC 和 25 条字幕，旁白为七句 CosyVoice 3.0，配乐为 V7。同目录保留两份 `.srt` 与媒体绑定的 `.mechanics.json`。 [联合时间轴](../../productions/light-in-water/timeline.json) · [配音编排](../../productions/light-in-water/voice_direction.json)

## 实际媒体观察

- 记录候选实际画面 19 个时点，覆盖开场水柱、接水盘与挡板、入射角变化、光路反射、光纤剥层、并列急缓弯，直至回到原装置。关水后的光点约在 7.50 秒切换，折射光约在 30.30 秒消失，急弯中的光路约在 64.83 秒离开纤芯，再开水约在 73.30 秒切换光点。开场光点在全景里较小，字幕提供位置线索。后段的光线为几何示意，使用条件见章节研究。 [科学研究](../../productions/light-in-water/research.md) · [画面判断的依据](../../productions/light-in-water/mechanics-plan.json)
- 解码和技术响度 PASS，混音 −16.7 LUFS、真峰 −3.0 dBTP。两版的技术机械回执 PASS，六段光路或动作经过 Blender 求值，静态光纤剥层经过实际抽帧。初次 Blender 在沙箱内以 `GRAPHICS_INIT_ERROR` 失败，原生 Metal 执行恢复并完成两版。
- 自动转写第 1–3 句归一化后一致，第 4–7 句存在「弯／观」「晃／矿」「得／的」「处／出」及儿化差异。连续原速审片、主观听感、这些差异是否实际由发音造成、感知同步和观众反应均为 UNKNOWN。

## 正式路径复查

制作前 `produce --next-topic` 返回当轮决定可用，制作后通过该入口导入绑定本地时间轴和候选片的完成记录，验证候选从待做移入完成历史。此验证显式使用 12 月 8 日的观察归档和本集账号证据。默认旧归档有历史本地媒体绑定待复查。 [选题入口与发布后回流](../topics/README.md) · [观众与运营验证](../plans/breakout-research-20261210.md)

选题发现定向测试 6 项通过。全量在临时放宽工作缓存预算后共运行 676 项，667 通过、8 跳过、1 错误。FAIL 为 `test_episode_uses_independent_picture_intervals_and_measured_narration` 在读取模拟的机械回执时传入 `MagicMock` 给 `json.loads`，同一错误在起始提交 `bed45c4` 已复现。默认预算另受本地约 14 GiB 生成缓存影响。

图文机会从家庭布线的具体问题出发，沿用本集核对过的全反射来源及原创图形。节目为本地候选，图文采用、平台发布及传播效果为 UNKNOWN。 [公众号选题交接](light-in-water-wechat.md)

## 画质优化版 · 2026-12-11

原版开场的水流像不透明的蓝管，关水后的光点较小且紧邻挡板支架。重做水流的半透明材质和布景照明，调整挡板朝向与支架位置，用暖色标出接水盘和挡板上的落点。光纤外皮、包层与纤芯采用更易区分的表面高光。七段镜头采用 EEVEE 32 采样重新渲染。导出为 1920×1080、30 fps、84.300 秒、2,529 帧，MP4 的 SHA-256 为 `c8616a2c0085f9fc514fc015593957d4216b4220c7d9b4954299e377ae7e2797`。 [优化版 MP4](../../output/light-in-water/关掉这股水，光会照到哪里-画质优化-candidate.mp4) · [同帧对比](../../output/light-in-water/画质优化-成片对比.jpg) · [联合时间轴](../../productions/light-in-water/timeline-quality.json)

实际 MP4 全长解码通过，AAC 流哈希与字幕文件均与原候选一致。抽看七段共 16 个时点。7.35 秒可见接水盘落点，7.60 秒可见关水后挡板点亮，73.55 秒可见重新通水后接水盘点亮。另核对折射、全反射、水流内光路、光纤剥层、急弯漏光与片尾画面。全片原速视听和独立验收为 UNKNOWN。
