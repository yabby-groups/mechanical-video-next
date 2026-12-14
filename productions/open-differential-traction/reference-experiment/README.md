# 差速器开场试验

`road.py` 从 V2 原创道路场景另存，增加车顶、车窗和灯，并调整冰面颜色。四秒试验使用 15 fps Blender Workbench 渲染；`output/reference-experiment/differential-opening-ab.mp4` 前四秒为 V2，后四秒为试验，音轨均来自 V2 前四秒。试验不替换 V1、V2 或既有 A/B。

当前抽查一帧仍能看出车辆和冰面高度简化，不能判断其达到真实产品或参考作品的表现水平。未完成连续原速观看、听审及与参考片段的动态对照；表现效果 UNKNOWN。声音并非为新画面重新设计。该片仅为局部工程试验，不能作为完整优化版或创作能力迁移成功的证明。

渲染须持有 `work/production.lock`，Blender 脚本参数为输出目录及 `open:4`。参考素材未进入试验视频。
