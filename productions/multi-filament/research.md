# Prusa MK4S 与 MMU3 自动换料

原厂产品说明确认 MMU3 有五路材料，机械选择后以同一打印头挤出。选择 MK4S 开放框架组合，打印机轮廓和换料器以原创定性模型表现。保留独立入口、共轴送料轮、带轴承的旋转压料件、横移选择器、检测点及单一出口的相对关系。部件比例、内部间距和动画节拍为示意。

- **选线**。活动选择器对准所选入口。原厂固件 `FeedToFinda::Reset` 调用 `selector.MoveToSlot`，`EngagingIdler` 等待选择器到位和压料件接合后才令送料轮推进。 [原厂固件](https://github.com/prusa3d/Prusa-Firmware-MMU/blob/48d4d920be0b5337aa6251489f5073bb5f878f1b/src/logic/feed_to_finda.cpp)
- **压料**。压料位置与送料轴的转动是两件事。沿轴的送料轮一并转动，旋转压料件让一路轴承压住料线。片中演示未压紧时送料轴空转，用于解释自由度。原厂换料程序先确认压紧和对位才推进。 [原厂产品](https://www.prusa3d.com/product/original-prusa-mmu3/) · [原厂压料件控制](https://github.com/prusa3d/Prusa-Firmware-MMU/blob/48d4d920be0b5337aa6251489f5073bb5f878f1b/src/modules/idler.cpp)
- **退线**。退旧线完成后才开始新一路送料。`ToolChange::StepInner` 中 `UnloadingFilament` 完成才进入 `FeedingToFinda`。检测点放开及随后退出选择器入口可查 `UnloadToFinda` 和 `RetractFromFinda`。镜头保留旧线先退出而后滑块横移的顺序。 [换料顺序](https://github.com/prusa3d/Prusa-Firmware-MMU/blob/48d4d920be0b5337aa6251489f5073bb5f878f1b/src/logic/tool_change.cpp) · [退线](https://github.com/prusa3d/Prusa-Firmware-MMU/blob/48d4d920be0b5337aa6251489f5073bb5f878f1b/src/logic/retract_from_finda.cpp)
- **检测**。新线到达 SuperFINDA 后继续送往打印头。`ToolChange::StepInner` 中成功的 `FeedingToFinda` 后进入 `FeedingToBondtech`。小钢珠与线接触的画面为放大示意，状态亮点是说明性叠加。 [换料顺序](https://github.com/prusa3d/Prusa-Firmware-MMU/blob/48d4d920be0b5337aa6251489f5073bb5f878f1b/src/logic/tool_change.cpp)
- **清色**。单喷嘴换线后仍需挤掉混合颜色。PrusaSlicer 的清料塔给换色提供独立挤出位置。画面示意颜色渐变、喷头在 X 导轨移动以及热床沿 Y 运动，不刻画切片器计算。 [清料塔](https://help.prusa3d.com/article/wipe-tower_125010)

本片验证的是几何相对关系与成功换料次序。具体固件速度、耗时、材料温度和失效概率没有实测；参考资料为网页与固件，不在成片使用原厂音画。
