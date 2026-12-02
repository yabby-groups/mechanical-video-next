# 资产质量与内容深度实证

基线为远端 `main` 的 `dd48dd940a1bc33882f3f6a555daec40f597f156`，包含 Visual Quality V2 的 `cc75142331aa395c05bd7c90b7d1c2b30578e2f5`。本地开工时工作树干净。媒体、试听、原厂参考图和 CAD 下载保存在本地忽略目录。下述媒体路径相对仓库根目录。

## 实际审计

- 旧 `scripts/import_asset.py` 只有本地 GLB 和 Blend 的注册入口。许可证字段保存声明，导入器要求至少两个网格，难以容纳只找到真实外壳或一个标准件的混合制作。缺少从 STEP 装配、零件名称、单位直到单集镜头的完整路径。
- EAS 式 `scripts/produce.py` 已能复用有源文件哈希的装配。`work/cache/assets` 实际有修正带 Blend 和伞机构装配。对应缓存用于特定场景和单集诊断，零件身份及镜头依赖由各脚本维护。新 `produce --episode` 常走单集内的 Blender 场景，CAD 注册结果以前没有同类接线。
- NTX、柜门铰链和既有五金场景可以按参数重建运动。柜门基线的视觉层直接调用相邻单集的 `block`、`cylinder` 和 `ring`，门上的铰杯是开口环，平面四杆属于明确标注的教学重建。原厂安装照片支持镀镍、铰杯、安装板和紧固件的可见轮廓，基线建模主要用了颜色和安装关系。缺少真实外壳资产、可直接映射的装配及镜头使用记录，使程序生成的几何默认承担了两种职责。
- 重新读了 NTX 76 秒正片、14.4 秒 V2 对照和 39 秒柜门的元数据，并抽查后两者的画面。NTX V2 的整机到内部转接具有可用的空间锚点。柜门约 9–13 秒的浅铰杯和暗圆片紧固件可从画面定位。机械正确性仍按相应资料和求值范围判定。基线完整连续观看及听审为 UNKNOWN。

## CODE_FIXED

- `produce --next-topic` 将同题资产记录、既有深度线索和片长参考送到候选及研究交接。Producer 在同一流程里依据实际产品核实结构和版权。
- `produce --episode` 按镜头准备 `asset_records`。源、转换、映射、实际读取的 Blend 和网格清单参与依赖核证。STEP 用 OpenCascade 装配读取、build123d 离散和 Blender 导入。IGES 能转几何，装配信息以源文件实际可取得的范围为准。按影片实际需求保留可单独指派的物体。分辨率和采样档位沿用正常生产。
- Blender 渲染可以使用模型级名称绑定。将 TT-02R 摆臂的 `steering_bellcrank` 映射到经清单校验的独立网格，再显式使用台架主孔作转动轴。TT-02 四锥齿轮的模型则与实际求值载架及输出轴同位绑定。核证对转角、载架平均值和小锥轮相对转角取样，不以视觉网格的细节冒充原厂接触面。
- 历史片的缓存和文件保留。新增记录及处理方式可提交，原始下载和缓存由本地保存。

## 真实来源与取舍

- 田宫 58631 的 TT-02 原厂页证实中央长轴、前后四锥齿轮差速器、树脂、轴距和轮胎尺寸。原厂手册目录提供 TT-02 与 TT-02R 的型号区分。对未取得可靠完整字节的 PDF 不引用内部绘图作实测。 [原厂产品](https://www.tamiya.com/english/products/58631/index.html) · [原厂手册目录](https://www.tamiya.com/english/rc/manuals.htm)
- anjrew 的 TT-02R A3 替代转向摆臂按提交 `c128bb66f95ca55990286d5b2da0a13081ac0deb` 下载。许可证 Apache-2.0，原始 STL SHA-256 为 `e63756c6fca9da1afc49b90c9c1ab775b41c370125f1ee22b4ddd04b46d8e770`。清单为 2,924 三角面，38 × 10 × 17 mm。模型进入 25–35 秒独立台架镜头，导入后施加展示比例、材质与摆动。源码明示前翼为作者设计的改装件，建模未采用。未找到能核清商业公开渲染权限的同款差速器 CAD。 [具体模型](https://github.com/anjrew/tamiya-tt-02r-cad/tree/c128bb66f95ca55990286d5b2da0a13081ac0deb/A3_steering_linkage) · [许可原文](https://github.com/anjrew/tamiya-tt-02r-cad/blob/c128bb66f95ca55990286d5b2da0a13081ac0deb/LICENSE)
- Eaton 27.367 秒原厂说明片在播放器运行，抽查约 2、9、18、24 秒。参考采用从轮胎进入传动部件并保留地面效果的方法。成片使用独立绘制的底盘、剖视和双侧附着示意。未听审该参考音轨。低附着讲解限于单个开放式差速器。速度与扭矩分别表述，条长为定性演示。 [Eaton 演示](https://www.eaton.com/us/en-us/products/differentials-traction-control/open-differential.html)

## 动态媒体

| 本地媒体 | 实际覆盖 |
| --- | --- |
| `output/asset-quality/hinge-ab-final-0.mp4` | 取柜门整机 0.6–1.975 秒状态，左基线右升级。机位、灯光、背景、动作和 Draft 6 相同。两侧都能定位铰链，封边和安装件的变化在整机尺度较小。 |
| `output/asset-quality/hinge-ab-final-1.mp4` | 取铰杯微距 5.0–6.375 秒，左基线右升级。新增卷边杯口、杯底、盲孔、安装耳螺座和十字槽。首次对照显示杯内露出木板，给实际门模型切出盲孔再复查。粗糙反射和未实测枢轴仍需保留。 |
| `output/asset-quality/hinge-reference-compare.jpg` | 左原厂安装照，右升级微距。对照柜角、门板、嵌入杯与紧固层次。两个视角、焦距和照明不同。 |
| `output/asset-quality/hinge-cad/hinge-cad-motion.mp4` | 铰杯近景采用另行制作的 STEP 十字槽头。Blender 中按安装位置实例化，并随原柜门动作保持相对位姿。 |
| `output/asset-quality/tt02-cutaway-ab.mp4` | 48–53 秒剖面修复前后动态对照。载架持续转动，剖面改在观察侧固定，恢复小锥轮可见性。 |
| `output/asset-quality/tt02-experiment-r3.mp4` | 77–108 秒停轮与附着。停轮镜头小块按实际转角点亮 0、1、2 个，低附着镜头两条定性条同步收缩。 |

柜门微距 A/B MP4 SHA-256 为 `5557e7956d14705d9e586db93524816a354154c708ec950dcd7d190921950b97`，整机为 `d1647508c498d0fc17235cb61d20915f453348d011ecc186598f15220e40311d`。柜门案以照相、拆分层次和装入板材的表现与车辆机制互证。另以项目自制 STEP 案例实测同一转换路径，保留了 `hinge → joint → pin` 层级、独立 `plate`、颜色和 6 mm 位移。30 × 20 × 12 mm 清单首次 5.434 秒，缓存 0.001 秒。这是交换链样件数据。柜门的十字槽螺钉头另沿同一链路进入实际渲染，2,312 三角面，最大尺寸约 5 mm，含排队的首次处理为 24.347 秒。该动态对照 SHA-256 为 `a10c26763d42510bc554dad0740b472a17a9efcfdf3842b035d8679db1bd60c2`。

## 新片与生产观察

TT-02 选题在同步器和咔嗒式扭矩扳手之间比较。抖音近期同龄反例说明早段可读性与播放量各需观察。后半段保留计圈和附着限制，以 24、72、168 小时对照前五秒、后段、收藏和千播归因关注。直接分层需求为 UNKNOWN。

默认入口通过 121 秒全片时间线。主线按 0–25 秒轮速反差及底盘定位，25–49 秒转向与齿轮装配，49–77 秒同速与差速，77–93 秒单侧固定实验，93–108 秒牵引取舍，108–121 秒回归整机。按影片所需动作划分时间。用同一个观察点连接全景、剖视和状态对照，使用 Neil 实测的 17 段音频及 V7 constant bed。

Producer 级别 L0 的局部画面修复包括铰杯露木、开场轮缘裁切、壳体遮挡以及实验缺少画面量。声画验收和平台数据仍为 UNKNOWN。整台 TT-02 几何、实物齿面接触、载荷、原厂 CAD 实测匹配以及未逐样验证的交换格式仍为 UNKNOWN。

## 核证与回归

定向回归 25 通过，涵盖资产来源及尺寸、零件映射、单集渲染、时长和缓存相关测试。全库在设备原有缓存超过默认限额时需用 `MVN_WORK_LIMIT_BYTES=16000000000` 运行。该次 665 个用例有 8 个跳过、3 个失败。两个磁盘预算测试按默认限制单独运行已通过。选题快照断言在原始 `dd48dd9` 实现上复现。另以 OpenCascade 实际生成 IGES 并转 GLB，未覆盖一份有供应商装配层级的 IGES 实件。

第三版动稿 SHA-256 为 `71222ce5015f9e5304d614d0165325d3fc903314bb7a01158e038a816e8c6b84`。原速动稿 `output/tt02-differential/两只车轮为什么不用一样快-preview-9.mp4`，手机版 `work/tt02-differential/episode/preview/两只车轮为什么不用一样快-preview-9-71222ce5015f9e53-phone.mp4`。剖视对照为 `f50bc5f22149f66ca221eea7f9689bb1160981fa8ff1c6cd8b12424d2ff2fca4`，实验修复片段为 `e9c3c3b70e7db5ea7d8a40623a42079b3be2c59d0a7c7cb3f846cb1134cd945b`。感知观察覆盖实际编码 MP4 抽样、手机尺度画面和相邻时刻。技术回放覆盖与完整听审分别记录。

## 最终候选片

`output/tt02-differential/两只车轮为什么不用一样快-candidate.mp4` 的 SHA-256 为 `ee4d53d291dd87dd467b7e6dc9803e71618b2a68f3adbe13b9f28caaa492f6f2`。用正式 `produce --episode` 输出 1920×1080、30 fps、3,630 帧、121.000 秒，含 48 kHz 双声道 AAC。音视频完整解码成功，机械报告中的技术及解码画面检查均为 PASS。12、25、35、49、62、77、93、108 秒共八个切点的两侧编码源帧验算 PASS。正式画面序列抽查包含同速／差速两种状态，计圈与附着限制均在最终文件中可见。25 秒从底盘切到台架替代件时有明显的空间跳转，通过独立镜头标明用途。齿轮副的原厂啮合、成片连续感知与独立验收仍为 UNKNOWN，文件保留 `candidate` 状态。

| 最终媒体与核证 | 本地路径 |
| --- | --- |
| 完整候选片 | `output/tt02-differential/两只车轮为什么不用一样快-candidate.mp4` |
| 手机版 | `output/asset-quality/两只车轮为什么不用一样快-candidate-ee4d53d291dd87dd-phone.mp4` |
| 机械与源帧核证 | `output/tt02-differential/两只车轮为什么不用一样快-candidate.mechanics.json` |
| 实际字幕 | `output/tt02-differential/两只车轮为什么不用一样快-candidate.srt` |
| 全长抽帧 | `output/asset-quality/tt02-final-overview.jpg` |
| 齿轮与停轮计数抽帧 | `output/asset-quality/tt02-final-mechanics.jpg` |
| 八个编码切点的相邻帧 | `output/asset-quality/tt02-final-cuts.jpg` |

正式渲染命令于 10:46:20 至 12:38:29 运行。九镜均采用原生 M3 Metal EEVEE Standard 32，Blender 报告的九次渲染累计 5,140.405 秒，平均每帧 1.416 秒，单镜 421.516–688.201 秒。抽样的 Blender 进程 RSS 约 478 MiB 以内，显存、其他进程和未采样峰值为 UNKNOWN。最终单集工作目录约 288 MiB。TT-02R 摆臂首次导入记录 1.458 秒，正式准备读取已校验缓存 0.002 秒。约 10:04 开始选题和查找，10:12 获得固定来源的模型字节，10:27 首次全片预演通过联合音轨调度，10:43 完成第三版全长动稿，12:38 候选片就绪。查找、建模、写作和渲染相互交叠，各人的独立工时为 UNKNOWN。第一阶段用户无需提供额外实物、截图、型号、资产或修法，最终用户验收待定。

视觉资产集成提交为 `6c91cfd`，新片与柜门对照制作源提交为 `5a636417f236cb32916f1d6a8de2e760b49fa39e`。最终核证记录随本文件提交至远端 `main`。
