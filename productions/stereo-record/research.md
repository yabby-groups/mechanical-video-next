# 一根唱针，怎么读出左右两个声道？

## 研究问题与依据

| 次序 | 追问与依据 | 适用范围 |
| --- | --- | --- |
| 从声音到材料 | 加州大学圣塔芭芭拉分校图书馆的《Tinfoil Recordings》正文第 1 段及馆藏照片描述 1877 年锡箔留声机。声音驱动膜片与刻针，手摇圆筒让锡箔经过针尖并留下凹痕。第 2 段说明锡箔脆弱，重放次数有限。片中用原创台架画出往返转换。 [UCSB](https://cylinders.library.ucsb.edu/history-tinfoil.php) | 口器、针架与表面做原理重建。历史片段不复原首次演示、人物语言或原始录音。 |
| 从一路到两路 | RIAA 的《Standards for Stereophonic Disc Records》B.1–4 指定同一槽内两路正交调制，采用 45°/45°，右声道对应外侧壁，两路等量同相形成横向调制。 [RIAA 标准转录](https://www.aardvarkmastering.com/riaa.htm) | 两条槽的同步麻烦、横向加上下的比较是教学推演。老式横向读法在片中只代表读取方向，实体旧唱头的可用性还取决于垂直顺性和针尖规格。 |
| 从槽壁到听音位置 | 取横向坐标 x、深浅坐标 z，单位方向 eL=(1,1)/√2 与 eR=(1,−1)/√2。位移在两轴上的分量对应理想两路，x=(L+R)/√2，z=(L−R)/√2。沿一轴运动时与另一壁相切，另一轴投影为零。翻转其中一路时位置从横向振动转为纵向振动。两音箱收到同信号、听众居中时可形成居中虚声像。 [RIAA 同上](https://www.aardvarkmastering.com/riaa.htm) · [Genelec 监听摆位](https://www.genelec.com/monitor-placement) | 蓝色在沟槽向心一侧，橙色在外侧。模型使用正交理想条件。实物通道分离有限，试听受扬声器、房间、相位、位置和播放器影响。 |
| 从针尖到电信号 | 铁三角 AT-VM95E 日文规格给出 VM 双动磁（Dual Moving Magnet）立体声唱头、铝悬臂和接合椭圆针。两组拾音线圈给出输出电压和 1 kHz 声道分离度。线圈内磁通随磁体运动而变，产生感应电压。 [Audio-Technica AT-VM95E](https://www.audio-technica.co.jp/product/AT-VM95E) · [OpenStax 电磁感应](https://openstax.org/books/university-physics-volume-2/pages/13-1-faradays-law) | 唱头剖面是同类换能原理。外壳、极靴、线圈位置和尺寸采用教学简化。唱针沿槽壁接触（Stylus rides in the groove）。沟槽宏观接触用圆形横截面表示，椭圆针的沿槽尺寸不由该段重建。 |
| 从转速到纹路密度 | Pspatial Audio《The Groove, the Modulations and the Stylus》内外圈分辨率段和图示。v=ωr，模板固定角速度，同频声波在内圈有更短的空间波长。示例 33⅓ RPM 外圈 0.509 m/s，内圈 0.196 m/s，同为 10 kHz 时约 51 μm 与 20 μm。 [Pspatial Audio](https://pspatialaudio.com/stylus_grooves.htm) | 画面取同样六个周期和约 2.3 倍长度差。原始参考的约 2.6 倍来自示例半径，不是每张盘的固定倍率。切刻电平、播放设置和唱针也影响内圈循迹。 |

## 立项

通过 `produce --next-topic` 核对了选题台账、已做的放映机、机械硬盘、磁带及在研缝纫机，再以 `produce --next-topic '黑胶唱片立体声'` 回查。正式入口未返回同题匹配。同步器具备真实换挡问题，进一步核对实际阻挡环和相位后才适合重建。字球有同样强的日常字形入口，还需确定同款零件的选择路径。唱片提供不同领域的机械传递、声音空间与电信号，并能在同一成片里直接兑现左右声道。抖音后台尚缺直接唱片需求及粉丝分层。放映机的 5 秒数据只用于设计「输入与结果同镜」假设。 [双平台既有复盘](../../docs/plans/operations-growth-review-20261203.md)

设想过按年份讲圆筒、虫胶、LP、唱头。保留了有画面且直接回答「声音怎样留在材料」的锡箔一段。现代内圈的约束由空间波长推出，历史叙事可就此说明为什么刻入声音后还得让它可读。刻刀反馈、RIAA 均衡、压片量产都值得另讲，本片让同一对声音从针尖完整走到左右音箱。

## 原创与范围

全部成片画面由本集 Blender 文件生成。低音和铃声为 `demo_audio.py` 生成的双声道教学音源，合奏复用各自合成波形。既有 V7 和正式 CosyVoice 3.0 频道配置沿正式入口混音。台架、软硬件示意、几何及声像均无实测数据冒称。来源限用于研究，未使用专利或第三方片段。
