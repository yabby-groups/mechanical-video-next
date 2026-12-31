# MV-010 螺丝进去了，板缝怎么还在？

选材从 [外部对照](../../operations/research/2026-12-29-multi-topic-discovery.md) 的订书机压头与底座同框、[尺钩](../../operations/research/2026-12-23-tape-measure-zero.md) 的松动疑问出发。订书机、PS-006、PS-007、PS-008 均已有作品。检查作品表、历史发布索引、题库、现有旁白与批次。MV-008 的杆头卡入与偏心牵拉、MV-009 的滚压成形都不回答上下板同时啮合为什么保留间隙。另两个开头“为什么上孔反而要大”“每转一圈，两块板差多少”都要观众先懂孔径或螺距。选拧到底仍留缝，让动作和后果同框，马上给出另一种结果，再追查下面的孔也放大会怎样。

## 实物与限度

[SPAX 1191010400403](https://www.spax.com/SPAX-Universalschraube-4-x-40-mm-200-Stueck-Vollgewinde-Senkkopf-T-STAR-plus-T20-4CUT-WIROX-1191010400403/1191010400403)，核对 Technische Details、[尺寸图](https://www.spax.com/media/12/e8/97/1798248754/MASSZEICHNUNG_SPAX-1191010400403.webp)及[木板上的实物](https://www.spax.com/media/51/04/8d/1788868850/A_SK_TSP_VGW_4CUT_A9J_NAH.webp)。钢、WIROX、T20、4CUT，沉头直径 8、全长 40、牙长 35、外径 4、芯径 2.6、螺距 2.4 毫米。原创几何，略去牙尖波纹及细小切刃，槽和尖端按轮廓简化。只研究旋入后的相对位移，不模拟切削。产品图仅核对，不入片。

[Woodsmith 安装说明](https://www.woodsmith.com/article/installing-woodscrews/) 的 stepped pilot hole 段解释上板让位与下板引导，原文光杆直径用于传统螺丝。这里特指全牙，过孔须让外牙自由通过，螺丝头要能承压。孔径不作通用建议。单线右旋，俯视顺时针一圈相对下板前进 2.4 毫米，若两处都完整啮合，上板相对螺丝的轴向位移大小相同，间隔不变。上板解除啮合后，头部着座才带动它。演示起始间隔 2.4、上板厚 14.4 毫米，配色区分两板，板未贴紧是预设条件。忽略压溃、打滑、变形和间隙，不据此判断承载或规定结构施工尺寸。

按仓库扳手的三维光栅化与流式编码、偏心扣的连续配音和混音方式制作。由仓库根目录执行 PYTHONPATH=. uv run python productions/screw-clearance/record.py，实录后用 cut.py 写测量值。保留实录 WAV 和对齐，画面复现无需重录。

[两孔剖面及 bridging 讨论](../../operations/research/2026-12-31-astra-original-20.md)补核夹紧、上下孔与保留间隙的关系。讨论只作工况交叉参考，不当成厂商承载或尺寸建议。
