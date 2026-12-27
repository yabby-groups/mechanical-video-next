"""Editorial beats for MV-002, grouped by continuous narration."""
TITLE = '温控阀就装在暖气片旁边，它怎么知道屋里有多冷？'
GROUPS = (
    ('reveal', 'pocket'),
    ('slots', 'partition'),
    ('uncover',),
    ('liquid', 'thrust', 'throat'),
    ('return', 'draft'),
    ('horizontal',),
    ('remote', 'remote-detail'),
)
IDS = [key for group in GROUPS for key in group]
CUT = {'liquid', 'thrust', 'throat', 'return'}
ROOM = {'reveal', 'pocket', 'slots', 'partition', 'uncover', 'draft', 'horizontal', 'remote', 'remote-detail'}
DISCOVERIES = dict(zip(IDS, (
    '厚窗帘前的座椅和帘后的暖气片分属两个空气环境。',
    '帘边和散热器之间能找到靠近暖气片的白色 K 感温头。',
    '白色外壳的长孔把感温元件暴露给当地空气的温度。',
    '固定在原地的感温头与沙发周围可以同时处于不同热环境。',
    '窗帘移至暖气片一侧，露出原位未调档的温控头。',
    '壳内密封感温液与供暖水分开。',
    '受热后，感温机构驱动细杆向阀体推进。',
    '在固定金属阀座旁，黑色阀瓣收窄过水间隙。',
    '相同机位下，复位簧让阀瓣离开阀座。',
    '不同来源的空气可能改变温控头附近的温度。',
    '横向感温头的位置偏离阀体正上方的热气通路。',
    '原厂有通过细管连接的远传感温产品。',
    '房间空气通过远端感温器影响原位置的阀门开度。',
), strict=True))
