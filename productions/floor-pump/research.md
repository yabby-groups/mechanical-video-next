# 落地自行车打气筒研究

问题是手柄上提时，为什么软管另一端的气没有被抽走。追查顺序为压缩成立的条件、气体何时跨过出口、回程如何重新充气，以及已充气的胎如何影响下一趟。用普通骑车人能验证的手柄阻力和胎压表收束。

- Park Tool PFP-8 产品页的 Details 与 Parts Diagram 显示 T 形把、桶身、宽脚踏、底座表、软管和夹持头，适配 Presta、Schrader 和 Dunlop。零件图第 1 页第 3 项（1087 Plunger Gasket）与活塞组件相邻。外观及可见装配参照该型号，桶底、气头内的具体止回位置、开启压力和密封截面未见于图。 [产品页](https://www.parktool.com/en-us/product/home-mechanic-floor-pump-pfp-8) · [零件图](https://www.parktool.com/assets/doc/product/PFP-8_parts.pdf)
- NASA Glenn 的 Animated Boyle’s Law 正文说明封闭气体在温度一定时压力与体积反向变化，动画以活塞表现。片中只显示压缩趋势，快压过程还有温度变化，蓝色标记表达方向或密度趋势。 [NASA Glenn](https://www.grc.nasa.gov/www/k-12/airplane/aboyle.html)
- 活塞和桶壁之间的密封限制了绕过活塞的漏气，体积变小时气压上升。单作用泵的吸气和排气发生在相反行程，出口的单向作用允许较高压力侧推开阀，回程封住反向通路。真实开启还取决于阀自身的开启压差。用一个出口阀代表这一功能，模型中的进气支路和阀瓣是教学示意。 [止回阀工作原理](https://tameson.com/pages/check-valves)
- 在定性模型中移走唯一的出口止回元件，保留相同的回拉位移和下游初始状态，展示下游存在压差时回流。实物可能在泵体、气头与轮胎气门有多重单向作用，实验没有把某个 PFP-8 零件拆掉，也没有断言实物在该改动下倒流。 [止回阀工作原理](https://tameson.com/pages/check-valves) · [PFP-8 零件图](https://www.parktool.com/assets/doc/product/PFP-8_parts.pdf)
- 步入较高的下游压力时，泵腔必须先达到更高的压力，等截面活塞因更大的压差而承担更大的载荷。开启时机的并排对照用于定性理解，阈值、速度、单次送气量都没有实测。胎压依据对应轮胎与轮圈限制和制造商说明。画面表盘没有推荐读数。 [NASA Glenn](https://www.grc.nasa.gov/www/k-12/airplane/aboyle.html) · [Park Tool Tire and Tube](https://www.parktool.com/en-us/blog/repair-help/tire-and-tube-removal-and-installation)

机械核对锚点。活塞带动密封沿筒内往复，出口开启后才显示流向下游的标记，回拉时关闭出口并开启教学进气支路。去掉模型唯一的止回件后才显示反向流动。两种下游压力的对照保持活塞位移相同。

所有动画模型本项目原创。公开资料作为事实核对和外观参照。纸面资料支持定性阀路，实际整机没有做压力、流量或故障测试。密封老化、气嘴漏气、阀芯堵塞的实物归因未进入片中，当前证据覆盖有限。
