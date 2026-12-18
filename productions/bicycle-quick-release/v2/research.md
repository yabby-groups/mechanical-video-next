# 自行车前轮快拆修订 · 实物与力学依据

## 实物重建

选用 **Shimano DEORE XT HB-M8000 前花鼓及前快拆总成 Y2A498010**。原厂规格列出 100 mm O.L.D.、133 mm 快拆选项、Center Lock、44/41 mm 两侧节圆。Universal Cycles 前轮商品条目列出件号、UPC 689228350199、全新和有货。模型以花鼓两侧锁母与叉端接触的外端面相距 100 mm 为比例基准。手柄、壳体、调节帽的细部尺寸来自照片比例估计。 [Shimano 规格及参考图片](https://productinfo.shimano.com/en/product/HB-M8000) · [原厂花鼓产品图](https://productinfo.shimano.com/images/spec/products/HB-M8000_zz_zz_STD_S1.png) · [前轮商品页](https://www.universalcycles.com/shopping/product_details.php?id=115252&attribute=289383) · [零售照片](https://www.universalcycles.com/images/products/large/115252.jpg)

原厂图用于比较花鼓轮廓、翼盘和侧面手柄弯曲，零售图用于比较扁弯手柄的正面轮廓、银色销端、圆角壳、调节帽和细钢杆。零售页同时列有后轮版，前后版商品共用主图，所以前轮轴向比例取自原厂规格与花鼓图。现有来源没有同件号的成套正交实拍，交付的三维正视、沿轴侧视和斜视供轮廓核查。蓝色前叉、车轮和刹车盘是符合这类 100 mm 快拆接口的装配环境，未指定整车型号。 [原厂规格和图片](https://productinfo.shimano.com/en/product/HB-M8000) · [零售页两种规格](https://www.universalcycles.com/shopping/product_details.php?id=115252&attribute=289383)

用 Shimano 的原厂资料目录交叉识别零件图 EV-HB-M8000-3868 和快拆用户手册 UM-3000H。原厂 PDF 直链本次返回 403。Sheldon Brown 的同类内藏凸轮实物给出从开放间隙到贴合的状态、放到底的相对方向，以及同类机构的拆解照片。Park Tool 的维修正文和图 2-51 补证装配与快拆端部外观。两家材料都未证实拆件为 Y2A498010。短预演采用同类资料约束的开合姿态和定性位移。局部剖视在同一套外形上展示内藏偏心的传力关系。Y2A498010 的凸轮轮廓、内部止挡、绝对开合角度和位移仍待同件号实物开盖核实。精确形状和数值留在镜头外，采用标明的原理重建。 [Shimano 资料入口](https://si.shimano.com/en/manual/search?model=HB-M8000) · [开合安装和内凸轮结构](https://www.sheldonbrown.com/skewers.html) · [同类内凸轮拆解照片](https://www.sheldonbrown.com/images/skewer-disassembled1.jpg) · [Park Tool 维修资料](https://www.parktool.com/en-us/blog/repair-help/wheel-removal-and-installation)

实物重建候选存于 `work/bicycle-quick-release/v2/xt-review/`，包括外观对照、装配与局部剖视及 7 秒开合预演。样图及动作入口接收输出目录和 `product`、`installed`、`section` 或 `motion` 模式，沿用 Blender 生产锁串行运行。旧 v2 的镜头定义和缓存待确认后按影响更新。时间轴的六处声音都对应机械接触、凸轮滑动或释放。现有旁白、CosyVoice 3.0 配音和 V7 音乐可复用。源照片仅用于本地研究对照。 [候选模型](xt_m8000.py) · [样图和动作入口](review_xt.py) · [声音事件](timeline.json)

## 观众要看见的关系

- **装配与受力。** 贯穿杆穿过中空的花鼓轴。两侧叉端夹在外侧夹面与内侧花鼓轴端锁母或端面之间。凸轮端壳体向内压一侧，拉杆向另一侧螺帽传递轴向拉力。两侧接触形成闭合的受力路径。定心弹簧服务于定位，教学剖面可以保持省略。 [实物及安装照片](https://www.sheldonbrown.com/skewers.html)
- **长手柄加小凸轮行程。** 看同一小段转角，手指处的切向行程是手柄有效长度乘以转角，壳体得到更小的轴向推进。在近似慢速、忽略摩擦时，输入力矩乘转角约等于轴向力乘轴向推进。更长的手柄和较小的局部推进共同带来机械优势。到峰顶的瞬间一阶推进量趋近于零，实际夹紧力仍受已施加的变形、刚度、摩擦与手柄能否到位约束。旁白落在「手多走一段，换来另一头更大的力」。 [OpenStax · Simple Machines](https://openstax.org/books/physics/pages/9-3-simple-machines)
- **空程与预紧。** 夹面接触前的推进主要收去游隙。接触后继续推进时，钢杆微伸，轮毂轴与夹持叠层受压，储有弹性能。螺帽设的是夹持堆叠相对凸轮行程的起点。放手后还有夹紧力，开合的同时使这部分变形建立或解除。 [间隙照片和轮毂轴受压说明](https://www.sheldonbrown.com/skewers.html) · [OpenStax · Spring Potential Energy](https://openstax.org/books/university-physics-volume-1/pages/8-1-potential-energy-of-a-system)
- **越最高点。** 对片中这一类机构，关闭止挡在峰值另一侧。此时仍有预紧，弹性回复力趋向让凸轮继续沿回落方向贴住止挡。反掰时先增大凸轮推进和钢杆张力，越过最高点后才释放。三维里让手柄、中心线、止挡以及钢杆形变的指示都按同一个角度状态更新。该说明限于越高点的结构和已有预紧的闭合状态。 [越高点与闭合止挡](https://www.sheldonbrown.com/skewers.html)

## 既有 v2 动画示意可核的关系

圆偏心示意沿用原集打开 `θ=0`、峰顶 `θ=π`、止挡 `θ=π+0.17` 的角度设定。推进量可用 `s=e(1−cos θ)` 定性演示，接触后取 `F≈k_eff·max(0,s−g)`，其中 `g` 为初始游隙，`k_eff` 是夹持系统的等效刚度。止挡比峰顶少推进约 `0.0144e`，在仍有预紧的示意中只出现轻微回落。此角度和位移均为动画参数。指示条保持同一纵标，若突出峰顶与止挡差异，另切局部放大窗并标「位移放大」。 [现有凸轮场景](../scene.py)

空程比较只改 `g`，其余几何、刚度和手柄输入能力相同。间隙过大时，走到止挡仍没压实或预紧偏小。初始间隙过小会更早进入加载段，抵达峰顶前可能超过同一示意手力，手柄停在坡上。用 `M=F·ds/dθ` 检查理想加载力矩关系，在相同最大输入力矩下表现提前停住。实际预紧值、可用手力和安全装配均依型号与实物而定，比较图只表达变量关系。成片使用自制三维、图形和拟音，配乐沿用 [频道 V7 权利记录](../../../docs/junge-theme-v7-rights.md)。

已试算一组可让三种结果同时成立的归一化示意。取 `e=k_eff=1`，将最大输入力矩设为 `0.60`。`g=2.05` 到止挡仍留间隙，`g=1.20` 闭合所需峰值约 `0.36`，可过顶并保有约 `0.79` 的相对预紧。`g=0.10` 所需峰值约 `1.21`，超过示意手力，动作停在峰值前。这组数只校核动画变量，画面无需显示数值。
