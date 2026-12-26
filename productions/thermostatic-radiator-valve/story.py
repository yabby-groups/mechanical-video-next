"""Picture boundaries and audible onsets, in 30 fps local frames.
Each first entry opens a recorded paragraph. Intermediate cuts refer to the recorded
word times in that paragraph, never a sentence length estimate.
"""
TITLE = '暖气从三拧到五，屋里就热得快吗？'
GROUPS = (
    (2, (('turn',0), ('open',47))),
    (6, (('passage',0), ('elbow',95), ('limit',157))),
    (10,(('numbers',0), ('slots',86), ('capsule',237))),
    (12,(('expand',0), ('pin',171))),
    (15,(('reduce',0), ('spring',97), ('passive',243))),
    (17,(('target',0),)),
    (19,(('roomwarm',0), ('reserve',109))),
    (23,(('draw',0), ('pocket',146), ('early',329))),
    (25,(('uncover',0), ('local',144))),
)
IDS = [key for _,group in GROUPS for key,_ in group]
ROOM = {'turn','slots','draw','pocket','uncover','local'}
DIAL = {'turn','open','limit','numbers','slots','target','roomwarm','reserve','draw','pocket','uncover','local'}
CUT = {'open','passage','elbow','limit','capsule','expand','pin','reduce',
       'spring','passive','roomwarm','reserve','early'}
# Sound starts on the first frame after rest. Limits below test the evaluated
# geometry at f-1 / f, including cases where the stem remains at its stop.
CUES = {
    'turn': (('knob-turn',10,'dial','setting',[2.999,3.001],[3.0011,3.07]),),
    'limit': (('knob-turn',126,'dial','setting',[2.999,3.001],[3.0011,3.07]),),
    'numbers': (('knob-turn',41,'dial','setting',[4.999,5.001],[4.94,4.9989]),),
    'pin': (('flow-down-cc0',87,'seat','gap',[2.7995,2.8005],[2.79,2.7994]),),
    'spring': (('flow-up-cc0',67,'seat','gap',[.6195,.6205],[.62055,.633]),),
    'target': (('knob-turn',123,'dial','setting',[2.999,3.001],[3.0011,3.07]),),
    'reserve': (('knob-turn',19,'dial','setting',[2.999,3.001],[3.0011,3.07]),
                ('flow-up-cc0',31,'seat','gap',[.6195,.6205],[.62055,.633]),),
    'draw': (('curtain-draw-cc0',85,'cloth','pulled',[0,.0001],[.00011,.004]),),
    'early': (('flow-down-cc0',41,'seat','gap',[3.7995,3.8005],[3.79,3.7994]),),
    'uncover': (('curtain-draw-cc0',22,'cloth','pulled',[.9999,1],[.996,.99989]),),
}
DISCOVERIES = dict(zip(IDS, (
    '暖气片旁的温控头从三转到五，固定三角指针没有转。',
    '刻度停在五，放大看，黑色阀瓣与金属阀座之间仍有间隙。',
    '水从左侧来，在固定座与橡胶阀瓣之间转向。',
    '沿同一条流道追到垂直于来水的暖气片接头。',
    '冷房间、原来已全开时，重看三到五，阀口停在原位。',
    '回转刻度，留下目标温度和实际开度的区别。',
    '旋钮长孔连通室内空气，空气从开孔接近感温包。',
    '切开白壳，琥珀色区域是感温液，和供暖水隔开。',
    '感温液受热，波纹管收短，推杆朝阀体移动。',
    '跟随推杆靠近橡胶阀瓣，阀瓣沿轴线靠向固定座。',
    '水路最窄处缩小，过水量下降。',
    '气温下降、推力减小，阀体里的复位簧将阀瓣顶回。',
    '把阀瓣、复位簧、推杆和波纹管连成一条传力链。',
    '同一个指针对应三和五，在这款 K 头上约为二十和二十八摄氏度。',
    '接近原来的目标温度时，三档下的开度已经变小。',
    '这次调高设定，复位簧可以让阀口开得更大。',
    '厚窗帘从暖气片和阀头前面拉过。',
    '转到侧面，帘子隔开沙发和阀头，阀头一侧的暖空气先升温。',
    '温控头所在处先热，阀门已经开始节流。',
    '把窗帘拨开，露出感温头的通风孔。',
    '温控头只响应周围的小范围空气温度。'
), strict=True))
