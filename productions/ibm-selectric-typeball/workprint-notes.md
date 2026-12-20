# IBM Selectric II 有声动稿

主标题「同一个 A 键，为什么能打出两种字？」封面用字球特写和片中同一行的两个小写 a，封面字为「同一个键 / 两种字形」。[动稿](../../output/ibm-selectric-typeball/selectric-ii-workprint.mp4) · [旁白](workprint-narration.txt) · [封面](../../output/ibm-selectric-typeball/selectric-ii-cover.jpg)

## 外部研究如何进入镜头

- 有田兄的换球演示多次回到纸面检验结果。这里从整机推近，剪接同一按键的两次动作，把第一次印字、掀扣换球和第二次印字连成因果。约 5.3 秒两枚字并排，结尾回到这张纸。 [原片](https://www.bilibili.com/video/BV17p4y1j7Ck/)
- 景深鲤鱼用铅芯把看得见的现象接到剖面。本片约 7.5 秒在球侧找到金色小写 a，随后换机位跟踪它如何被两条钢带送到纸前，再从纸边看它压上色带。按键和纸面负责提出问题，剖视才回答机器怎样选字。 [原片](https://www.bilibili.com/video/BV1bFmUzWEf7/)
- 同题内部演示提供了观察实机的机会，也提示了长时间同尺度观看的局限。本片把键下选字、球座和纸边分成不同空间，慢放接常速动作示意，再让固定的纸成为进字参照。两个短打字音先确认结果，换球扣响、选字机构和撞击声分别对应动作。本集模型、镜头、字形绘制和拟音均为原创制作。 [同题对照](https://www.bilibili.com/video/BV1Jg4y1y77k/) · [研究记录](research.md)

## 机械依据与表达范围

- 换球用扣柄和立柱的约束关系表现。三角朝压纸滚筒，字球沿立柱竖直拔出和插入。两颗球分别按 Courier 12 和 Courier 12 Italic 重绘，小写 a 同位。 [用户手册印刷页 3、23](https://site.xavier.edu/polt/typewriters/IBMSelectricII.pdf) · [字位交叉核对](preview-notes.md)
- 键杠杆使带凸齿的选字片落到滤轴的作用范围。动力轴推动该片，凸齿再挑动相应拨杆。镜头表现选择原理，凸齿排布为局部示意。两条彩色钢带显示字车附近各自的路径，完整回路与端部导轮留在画外。 [维修手册印刷页 12–14、29–32](https://bitsavers.trailing-edge.com/pdf/ibm/typewriter/selectric/S241-5615-1_Selectric_7X1_7X3_7C5_8X2_8X5_Service_Manual_1972.pdf)
- 色带先抬到纸前，凸字随整颗球前摆，夹着色带接触纸面后退回。纸张保持原位，进字棘爪短暂脱齿并寻到下一齿，发条拉动字车，长孔内的销随字车走满一个步距。局部几何与相位为演示近似，仅突出控制步距的棘爪，动作速度也属示意。整机步距按 12 CPI 取约 2.12 mm。 [维修手册印刷页 23–24、39–40](https://bitsavers.trailing-edge.com/pdf/ibm/typewriter/selectric/S241-5615-1_Selectric_7X1_7X3_7C5_8X2_8X5_Service_Manual_1972.pdf)

## 检查与用时

动稿为 70.75 秒，960 × 540，24 fps，共 1,698 帧。使用 CosyVoice 3.0 频道音色、V7 和按动作编排的原创拟音，混音为 48 kHz 双声道。成品通过完整解码，综合响度 −16.5 LUFS，真峰值约 −2.0 dBTP。

从成品取 49 个时间点的画面，覆盖整机、换球、两个纸面字形、金色字、键下选字、钢带定位、击打和进字。第一版侧视里压纸滚筒端面遮住了部分纸面，复核后只重渲慢放击打镜头。最终在 44.34 秒看见球把色带压向纸面，46.60 秒球退回时能看见纸上的 a。当前会话无法连续观看或感知鉴听，语音表现、视听节奏及混音听感尚未完成实审。

2026 年 12 月 19 日 09:21:43 至 09:43:27（北京时间），从本轮开始至最终文件画面核对用时约 22 分钟。八段语音合成约 4 分 26 秒，主要渲染两批约 7 分 34 秒，击打镜头复查后补渲约 42 秒，最后一次混音、合成和封面导出约 13 秒。

MP4 SHA-256 `e477682e244079990dd8a276e889256bc8d0e0e090e18edf54c20a1f3af05727`

## 复现

保留的原始镜头缓存按[核心预演复现命令](preview-notes.md#文件复现)生成。以相同的 `work/production.lock` 调用 Blender，在 `--python` 后使用 `productions/ibm-selectric-typeball/workprint_scene.py`，并传入 `-- --frames work/ibm-selectric-typeball/workprint/frames`。已存在的镜头帧直接复用。频道语音和 V7 按项目现有设置读取，八段语音及临时声轨保留在本地工作目录。

```sh
episode=productions/ibm-selectric-typeball
base=work/ibm-selectric-typeball
PYTHONPATH=. uv run python "$episode/assemble_workprint.py" \
  --cached "$base/final-preview-frames" --work "$base/workprint" --output "$episode"
```
