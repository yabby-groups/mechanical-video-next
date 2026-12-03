# 三角钢琴击弦机

先观察同一琴键短间隔连击，问题是第二槌凭什么能在琴键还没回到最高点时出发。题材台账和现有单集目录无匹配。以 Yamaha 图示中的现代三角钢琴击弦机为具体实现，以图示和演示能支持的行为为边界。零售型号、调节行程和复奏频率没有核实。

- Yamaha 的 The Structure of the Piano 正文及 Schematic Rendering of a Grand Piano 显示琴键按下时琴槌从琴弦下方击弦。观察路径从键前端沿枢轴到琴槌，再跟到同一根弦。 [结构和整机](https://www.yamaha.com/en/musical_instrument_guide/piano/mechanism/mechanism002.html)
- Yamaha 的 What is a Piano’s “Action”? 中 Modern action 图和文字说明琴键无需完全松开即可再次击弦，复奏机构让琴槌在未完全返回静止位置时做好下一击准备。实际读取 3 秒的原厂 GIF，约 0.25 秒标注 Repetition lever，约 1.25–1.75 秒可见槌头上移，约 2.00 秒接近上弦平面，约 2.75 秒下降。GIF 为原理参照，无连续听审。 [描述](https://www.yamaha.com/en/musical_instrument_guide/piano/mechanism/mechanism003.html) · [原厂动画](https://www.yamaha.com/en/musical_instrument_guide/common/images/piano/mechanism_f03_01.gif)
- Yamaha 同页 Muting the Sound Is Also Important 说明制音毡在松键后从上方接触琴弦，终止振动。击弦的准备和让弦停止振动是两件相邻的任务。选普通带制音器的音，条件为延音踏板未踩下。振幅与延音时长无本轮测量。 [制音器照片和说明](https://www.yamaha.com/en/musical_instrument_guide/piano/mechanism/mechanism003.html)
- 同页对照完全回位与部分回位。对比镜用原厂说明支持的工作状态，从同一静止条件施加同一组短间隔按键；简单回位方案只用于教学对照，几何与调节参数未据实物核实。画面用两颗可见触弦事件解释第二声，正式制作时应先核证托槌、顶杆脱开和重新就位的实际接触面。适用范围为图示的现代三角琴击弦机。

未进入当前方案的分支包括各厂调节故障、立式与三角琴的通用性能比较、发明故事及具体复奏指标。缺少同型实物、故障观察或足够的比较条件。此题验证 Research 到 Treatment 和 Blueprint 的转换。

## 成片依据和尺度

- 外观以 Yamaha C3X 的原厂产品图和 CX Series 对琴腿、三踏板总成及琴箱的说明为参照。用琴箱轮廓、键盘、支盖杆和踏板建立方位。内部以 Yamaha 的现代击弦机动作图为依据，尺寸用工作原理重构。C3X 拆检、调节尺寸、实际键程和逐件材质仍为 UNKNOWN。 [Yamaha CX Series](https://usa.yamaha.com/products/musical_instruments/pianos/grand_pianos/cx_series/index.html)
- Christopher Smit 的 Jack and Let-Off Button 图及正文描述顶杆短臂被挡钮限制、顶杆转动退出滚轮。Back Check 单件说明确认接槌件装在键后，接住击弦后的回落琴槌。Repetition Mechanism 图及正文显示分叉复奏杆、弹簧和琴槌滚轮，部分松键后弹簧抬起复奏杆。复奏对照是一致输入下改变支承的定性模型。 [脱进](https://www.piano.christophersmit.com/jack.html) · [接槌木](https://www.piano.christophersmit.com/popUp/backCheck.html) · [复奏机构](https://www.piano.christophersmit.com/repetitionMech.html)
- Damper 正文说明单键抬起制音杆与垂线，松键后毡垫接触琴弦。右踏板通过共用机构抬起有制音器的音区，最高音区可没有制音器。保留同一组弦作先后对照。蓝色波形为夸张示踪，三根钢弦的尺寸、频率和衰减时长均为示意。 [Damper](https://www.piano.christophersmit.com/damper.html) · [Pedals](https://www.piano.christophersmit.com/pedals.html)

所有出镜三维画面由本项目创建。来源网页、原厂照片和动作示意仅用于研究。
