# 从单键到一小句琴声

开头问同一个键没完全回位为什么能再响。先在同输入对照中把第二击的机械条件讲清，再用三角琴的整机和同一条键列把两项已经解释的能力放在一段演奏里。原创四音动机为 C4、C4、E4、G4。第一个键部分回位时复击，后续换键。右踏板压下后，松开的有源琴键所对应的制音器仍抬着，几个音短暂重叠。松踏板后这些毡垫落到各自的弦上，琴声衰减。 [部分回位与复奏](https://www.yamaha.com/en/musical_instrument_guide/piano/mechanism/mechanism003.html) · [延音踏板](https://www.piano.christophersmit.com/pedals.html)

并列五组中音区机构复用片中单键几何。画面跟踪其中三个带制音器的音。共同抬升关系用金色横杆示意。键程、动作比例、弦振图形、实琴的踏板连接尺寸、共鸣和声学衰减均为定性表达或未测量。

钢琴声音来自 Alexander Holm 的 **Salamander Grand Piano v3**（CC BY 3.0），录制对象为 Yamaha C5。C4 使用两层采样，其余两音由 D♯4、F♯4 样本各上移一半音，均经起音对齐、增益调整和按制音时点收音。乐句、音符时序和剪辑由本项目编排。画面是三角钢琴工作原理重构，录音来自采样乐器。 [采样和许可](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html#SalamanderGrandPiano) · [固定版本](https://github.com/sfzinstruments/SalamanderGrandPiano/tree/3382bf9496bba2486f5ab0de55a264d1dfc38404) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

从仓库根目录运行 `uv run --locked python -m productions.grand-piano-action.prepare_performance` 准备本地声音，再运行 `uv run --locked python -m productions.grand-piano-action.blueprint` 绑定声音哈希。
