"""连续闪避要付代价：每多滚一次冷却就更长，否则可以一直无敌。构造参数 iframe 与 cooldown 为正有限数且 cooldown 不小于 iframe，penalty 为非负有限数，否则抛 ValueError。request(t) 请求闪避返回是否成功；hit(t, dmg) 受击返回是否打断无敌；invulnerable(t) 返回是否无敌；streak() 返回当前连续闪避次数；remaining_cd(t) 返回冷却剩余；interrupted() 返回打断次数。边界：t 为负、t 为 NaN、cooldown 小于 iframe、iframe 为 0、dmg 为负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 request 与 hit 交替执行总耗时不超过 200 毫秒；朴素做法遍历时间线，必然超时。结构性要求：必须维护「最近起点 + 连续次数 + 是否被打断」三张状态，冷却由三者一次算出。领域约束：第 n 次连续闪避的冷却必须为 cooldown + penalty*(n-1)，受击打断后连续次数清零。"""


class DodgeChain:
    """连续闪避要付代价：每多滚一次冷却就更长，否则可以一直无敌。构造参数 iframe 与 cooldown 为正有限数且 cooldown 不小于 iframe，penalty 为非负有限数，否则抛 ValueError。request(t) 请求闪避返回是否成功；hit(t, dmg) 受击返回是否打断无敌；invulnerable(t) 返回是否无敌；streak() 返回当前连续闪避次数；remaining_cd(t) 返回冷却剩余；interrupted() 返回打断次数。边界：t 为负、t 为 NaN、cooldown 小于 iframe、iframe 为 0、dmg 为负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 request 与 hit 交替执行总耗时不超过 200 毫秒；朴素做法遍历时间线，必然超时。结构性要求：必须维护「最近起点 + 连续次数 + 是否被打断」三张状态，冷却由三者一次算出。领域约束：第 n 次连续闪避的冷却必须为 cooldown + penalty*(n-1)，受击打断后连续次数清零。"""

    def __init__(self, iframe, cooldown, penalty):
        """构造"""
        raise NotImplementedError

    def request(self, t):
        """请求"""
        raise NotImplementedError

    def hit(self, t, dmg):
        """受击"""
        raise NotImplementedError

    def invulnerable(self, t):
        """是否无敌"""
        raise NotImplementedError

    def streak(self):
        """连续次数"""
        raise NotImplementedError

    def remaining_cd(self, t):
        """冷却剩余"""
        raise NotImplementedError

    def interrupted(self):
        """打断次数"""
        raise NotImplementedError
