# 石英钟的秒针，为什么每秒跳一次？

## 转子、轮系与外观

- 应用参照选 Young Town 12888S 和 12888ST。原厂 12888S 标为 Standard Step Quartz Clock Movement，并展示外壳、同轴针轴和后部电池槽。12888ST 的规格为 “Second Hand Motion:Sweep”，原页描述为 “smooth, continuous sweeping motion”。原厂页未公布内部齿数及扫秒驱动频率。本片的钟面为原创通用设计，扫秒侧以每秒八次微步示意更细的运动。 [12888S](https://www.youngtownco.com/en/product-496464/Standard-Step-Quartz-Clock-Movement-12888S.html) · [12888ST](https://www.youngtownco.com/en/product-493625/Continuous-Sweep-Clock-Movement-12888ST.html)
- Chris Woodford 给出实际拆开的闹钟机芯。左图为线圈和铁磁定子，右图加入带白色小齿轮的两极永磁转子，第三张展示相邻的大齿轮。文中记录用电池可见小白齿轮每秒被驱动一次。教学生成的齿轮布置独立于该机芯和厂商型号。动作因果可概括为 “Stepping motor drives gears which move the hands” 和 “Seconds hand driven by gears”。 [How does the motor work?](https://www.explainthatstuff.com/quartzclockwatch.html#motor)
- 单线圈 Lavet 型转子在两次极性相反的脉冲下分别前进半圈。定子内缘的几何不对称提供断电停车偏角。片中标出的两个极性及红蓝面属于场示意，转子轨迹用于读动作顺序。所用关系是 “Alternating pulses and asymmetrical stator”。齿轮示意用 10∶60 与 12∶60，两个外啮合反向，共 30∶1。同轴指针转过 180° ÷ 30 = 6°。齿形及加速曲线用于显示方向和节拍，接触应力、力矩及型号内部齿形未测。 [Lavet-type stepping motor](https://handwiki.org/wiki/Engineering:Lavet-type_stepping_motor) · [实物拆解照片](https://cdn4.explainthatstuff.com/quartz-clock-stepper-motor2.jpg)

## 从广播机柜到石英叉

- 精工《Our Heritage》的 “The quartz revolution” 记录 1959 年供广播站的大型石英钟超过大书柜尺寸。1967 年制成腕表大小的原型，1969 年推出 Quartz Astron。节目用仪器机柜和腕表作原创历史场景示意，实际表盘、外壳及机柜细节以档案为准。时间线聚焦精工记录的缩小过程。 [精工原始档案](https://www.seikowatches.com/global-en/special/heritage/)
- 石英材料的直接与逆压电效应分别把机械形变与电信号相连。振荡电路的反馈补偿耗散；供能来自电源。微型叉齿按视觉需要大幅放慢和放大，金属音叉只用于说明共振。Epson 给出实际 32.768 kHz 调谐音叉晶体单元的外形、频率和安装规格。 [Epson 晶体单元](https://www.epsondevice.com/crystal/en/products/crystal-unit/) · [Quartz Crystal Oscillator](https://www.allaboutcircuits.com/textbook/semiconductors/chpt-9/quartz-crystal-oscillators/)
- 32768 等于 2 的十五次方。每一级用前级的完整翻转周期减半，十五级得到每秒一次完整周期。图中只演示前三次连续减半，随后给出第十五级结果。芯片怎样把整周期变成短脉冲是另一个环节。片中频率为常见标称值，石英器件存在温差与精度规格。 [Binary divider 及 32768 Hz 图解](https://www.explainthatstuff.com/quartzclockwatch.html) · [Epson 晶体规格](https://www.epsondevice.com/crystal/en/products/crystal-unit/)

## 选题与范围

开放立项读取 542 条反馈观察及案例正文，单题查重无匹配，另查制作目录及发布选题。螺旋扶梯可从两侧速度差进入商场建筑，现有同型号回程证据不足。机械腕表擒纵已有在研储备。石英挂钟先给观众一眼可试的现象，随后能从磁、齿轮追到计数和材料，并比较另一款面向同用途的走针设计。直接同题归因及细分受众兴趣缺证，按探索题记录。 [双平台 12 月 4 日实际复盘](../../docs/plans/operations-growth-review-20261204.md)
