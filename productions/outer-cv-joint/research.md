# 外球笼结构与运动依据

## 轮端和钢球传力

SAE 的《Ball Behavior Analysis of Rzeppa Constant Velocity Joint》摘要确认 Rzeppa 型常用于前驱车半轴轮端。研究描述内外滚道、保持架和钢球之间的载荷交换，并指出滑移、钢球自转及受力分析需要独立验证。期刊摘要原文为 “The Rzeppa type constant velocity joint (CVJ) is usually selected as the wheel side joint of a drive shaft for front wheel drive automobiles.” [SAE 2016-01-1135](https://doi.org/10.4271/2016-01-1135)

日本机械学会论文《Study on ball force fluctuation of Rzeppa constant velocity joint》给出传力依据。“This type of joint transmits driving torque through balls provided in the joint.” 本片追踪一颗球以说明路径，实际球载随相位而变。六颗球为选定的教学构型，未绑定到具体车型或型号。 [JSME 论文摘要](https://www.jstage.jst.go.jp/article/transjsme/85/869/85_18-00381/_article/-char/en)

## 台架对照

MathWorks Simscape Universal Joint 的说明为 “The fluctuation increases as the bend angle increases.” 其上下文说明两轴平均角速度相同，偏折时瞬时速度波动。本片十字轴采用交于一点的两轴和彼此垂直的两销。若两轴夹角为 β、输入相位为 a，本片的标记定义给出 `b = atan2(sin(a), cos(β) cos(a))`。展开角度后求导，速度比为 `cos(β)/(sin²(a) + cos²(β) cos²(a))`，一圈内出现两次快于输入和两次慢于输入。30° 固定夹角时分别约为 1.155 和 0.866 倍，这些数值只用于检查台架。 [MathWorks Simscape Universal Joint](https://www.mathworks.com/help/sm/ref/universaljoint.html)

球心在两轴的角平分面内，转轴两侧的半角相同。本片用相同轴端相位和角平分面内的球心轨迹表达理想等速运动。保持架和内、外滚道的真实形状、接触点、钢球自转和载荷分配没有通过当前三维模型验证。两套台架以相同输入速度和相同的固定夹角做比较。 [SAE Rzeppa 部件与接触研究](https://doi.org/10.4271/2016-01-1135)

## 防尘套和素材

AA1Car 的维修资料用开裂防尘套说明润滑脂流失与外界杂质进入。原文为 “will not provide any protection against joint contamination from road splash, water or dirt.” 剖开和移开防尘套是本片的观察处理。 [CV Joint and CV Boot Repair](https://www.aa1car.com/library/cvjoint2.htm)

作品画面采用自行建模和动画。参考影片及资料照片仅供研究。在声轨中使用项目登记的 V7，并使用允许用于本频道的合成音色参考生成 CosyVoice 3 旁白。 [V7 配乐登记](../../assets/audio/metadata/junge-theme-v7.json) · [语音来源](../../config/voice-profile.json)
