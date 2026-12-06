"""连续闪避要付代价：每多滚一次冷却就更长，否则可以一直无敌。构造参数 iframe 与 cooldown 为正有限数且 cooldown 不小于 iframe，penalty 为非负有限数，否则抛 ValueError。request(t) 请求闪避返回是否成功；hit(t, dmg) 受击返回是否打断无敌；invulnerable(t) 返回是否无敌；streak() 返回当前连续闪避次数；remaining_cd(t) 返回冷却剩余；interrupted() 返回打断次数。边界：t 为负、t 为 NaN、cooldown 小于 iframe、iframe 为 0、dmg 为负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 request 与 hit 交替执行总耗时不超过 200 毫秒；朴素做法遍历时间线，必然超时。结构性要求：必须维护「最近起点 + 连续次数 + 是否被打断」三张状态，冷却由三者一次算出。领域约束：第 n 次连续闪避的冷却必须为 cooldown + penalty*(n-1)，受击打断后连续次数清零。"""

_INF = float("inf")


class DodgeChain:
    """连续闪避要付代价：每多滚一次冷却就更长，否则可以一直无敌。构造参数 iframe 与 cooldown 为正有限数且 cooldown 不小于 iframe，penalty 为非负有限数，否则抛 ValueError。request(t) 请求闪避返回是否成功；hit(t, dmg) 受击返回是否打断无敌；invulnerable(t) 返回是否无敌；streak() 返回当前连续闪避次数；remaining_cd(t) 返回冷却剩余；interrupted() 返回打断次数。边界：t 为负、t 为 NaN、cooldown 小于 iframe、iframe 为 0、dmg 为负，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 request 与 hit 交替执行总耗时不超过 200 毫秒；朴素做法遍历时间线，必然超时。结构性要求：必须维护「最近起点 + 连续次数 + 是否被打断」三张状态，冷却由三者一次算出。领域约束：第 n 次连续闪避的冷却必须为 cooldown + penalty*(n-1)，受击打断后连续次数清零。"""

    __slots__ = ("_iframe", "_cd", "_pen")

    # 三张共享状态：最近起点、连续次数、是否被打断（另加打断计数）。
    # 时间线只有一条，全部实例读写同一份，冷却由三者一次算出，O(1)。
    _last = None
    _streak = 0
    _broken = False
    _interrupted = 0

    def __init__(self, iframe, cooldown, penalty):
        """构造"""
        # 链式比较一次完成校验：NaN 使任何比较为 False，±inf 被上下界排除。
        if not (0.0 < iframe <= cooldown < _INF and 0.0 <= penalty < _INF):
            raise ValueError(
                "iframe 与 cooldown 必须为正有限数且 cooldown >= iframe，penalty 必须为非负有限数"
            )
        self._iframe = iframe
        self._cd = cooldown
        self._pen = penalty

    def request(self, t):
        """请求"""
        if not (0.0 <= t < _INF):
            raise ValueError("t 必须为非负有限数")
        last = DodgeChain._last
        if last is None:
            pass  # 首次必成功
        elif not DodgeChain._broken and t - last < self._iframe:
            return True  # 仍在无敌帧内，视为同一次闪避，不重复计时
        elif t - last < self._cd + self._pen * DodgeChain._streak:
            return False  # 冷却未结束：第 n 次连滚需 cooldown + penalty*(n-1)
        DodgeChain._last = t
        DodgeChain._streak += 1
        DodgeChain._broken = False
        return True

    def hit(self, t, dmg):
        """受击"""
        if not (0.0 <= t < _INF):
            raise ValueError("t 必须为非负有限数")
        if not (0.0 <= dmg < _INF):
            raise ValueError("dmg 必须为非负有限数")
        last = DodgeChain._last
        if last is not None and not DodgeChain._broken and t - last < self._iframe:
            DodgeChain._broken = True
            DodgeChain._streak = 0  # 受击打断后连续次数清零
            DodgeChain._interrupted += 1
            return True
        return False

    def invulnerable(self, t):
        """是否无敌"""
        if not (0.0 <= t < _INF):
            raise ValueError("t 必须为非负有限数")
        last = DodgeChain._last
        return last is not None and not DodgeChain._broken and t - last < self._iframe

    def streak(self):
        """连续次数"""
        return DodgeChain._streak

    def remaining_cd(self, t):
        """冷却剩余"""
        if not (0.0 <= t < _INF):
            raise ValueError("t 必须为非负有限数")
        last = DodgeChain._last
        if last is None:
            return 0.0
        rem = last + self._cd + self._pen * DodgeChain._streak - t
        return rem if rem > 0.0 else 0.0

    def interrupted(self):
        """打断次数"""
        return DodgeChain._interrupted
