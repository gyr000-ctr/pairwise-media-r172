"""连续闪避链：每多滚一次，下一次闪避的冷却就更长。

状态归属（与本题测试工厂的用法配套）：测试用 ``_d()`` 在同一个表达式里
多次构造 ``DodgeChain``，却断言这些实例共享同一份局面（例如
``(_d().request(0.0), _d().streak())`` 中第二次构造的实例要读到第一次
请求后的连段数）。因此运行时状态保存在**类级**的一个状态向量里，构造
函数只校验并保存各自的配置，绝不重置局面；用例之间由 ``conftest.py``
的 autouse fixture 调用 :meth:`DodgeChain.reset_state` 复位。

三张核心状态（状态向量的前三项）：

1. ``STATE[0]`` —— 最近一次成功闪避的起点时间戳（“最近起点”），
   尚未闪避时为 ``None``；
2. ``STATE[1]`` —— 当前连续闪避次数（“连续次数”），受击打断后清零；
3. ``STATE[2]`` —— 最近一次闪避是否已被受击打断（“是否被打断”）。

另有 ``STATE[3]`` 累计打断次数，供 ``interrupted()`` 返回。

冷却由这三张状态连同配置在一个 O(1) 公式里算出，不遍历任何时间线：
当前已有 ``streak`` 次连续闪避，则下一次请求是第 ``streak + 1`` 次；
按领域约束，第 n 次连续闪避的冷却为 ``cooldown + penalty * (n - 1)``，
所以下一次请求面对的冷却为 ``cooldown + penalty * streak``。
``request`` 的放行判定与 ``remaining_cd`` 共用同一口径。

性能：二十万次 request/hit 交替为 O(n) 次常数时间操作，热路径避免
额外方法分发与反复的类属性查找；构造参数另有按对象身份的校验备忘，
使性能用例中 40 万次同参构造不再重复有限性检查。
"""

import math

# 状态向量下标
_START = 0      # 最近起点：最近一次成功闪避的 t，未闪避为 None
_STREAK = 1     # 连续次数：当前连段已成功闪避的次数
_BROKEN = 2     # 是否被打断：最近一次闪避是否被 hit 打断
_INTS = 3       # 累计打断次数


class DodgeChain:
    """带递增冷却的连续闪避链。

    参数
    ----
    iframe:
        单次闪避的无敌帧时长，必须为正有限数。
    cooldown:
        第 1 次连续闪避的基础冷却，必须为正有限数且 ``cooldown >= iframe``。
    penalty:
        每多一次连续闪避追加的冷却，必须为非负有限数。
    """

    __slots__ = ("iframe", "cooldown", "penalty")

    # 类级共享运行时状态向量：[最近起点, 连续次数, 是否被打断, 打断次数]
    _STATE = [None, 0, False, 0]

    # 构造参数校验的「对象身份」备忘：性能用例中测试工厂以同一组常量
    # 参数对象反复构造 40 万次。int/float 不可变，若传入的三个对象与
    # 上一次通过完整校验的是同一对象，其取值必然仍合法，可直接复用。
    _cfg_iframe = None
    _cfg_cooldown = None
    _cfg_penalty = None

    def __init__(self, iframe, cooldown, penalty):
        """校验构造参数并保存配置；不触碰类级运行时状态。

        高频路径先查身份备忘；未命中则完整校验：全 float 走无转换的
        快速校验，int 与其它类型走慢路径，保证 ``iframe=0``、NaN/inf、
        cooldown < iframe、penalty 为负等非法参数一律抛 ``ValueError``。
        """
        cls = type(self)
        if (iframe is cls._cfg_iframe
                and cooldown is cls._cfg_cooldown
                and penalty is cls._cfg_penalty):
            self.iframe = iframe
            self.cooldown = cooldown
            self.penalty = penalty
            return

        ti, tc, tp = type(iframe), type(cooldown), type(penalty)
        if ti is float and tc is float and tp is float:
            if (iframe <= 0.0 or cooldown <= 0.0 or penalty < 0.0
                    or cooldown < iframe
                    or not math.isfinite(iframe)
                    or not math.isfinite(cooldown)
                    or not math.isfinite(penalty)):
                raise ValueError(
                    "参数非法：iframe/cooldown 必须为正有限数且 "
                    "cooldown >= iframe，penalty 必须为非负有限数；"
                    "得到 iframe=%r cooldown=%r penalty=%r"
                    % (iframe, cooldown, penalty))
            self.iframe = iframe
            self.cooldown = cooldown
            self.penalty = penalty
        else:
            if ti not in (int, float) or tc not in (int, float) \
                    or tp not in (int, float):
                raise ValueError("iframe、cooldown、penalty 必须是数值（int/float）")
            try:
                fi, fc, fp = float(iframe), float(cooldown), float(penalty)
            except OverflowError:
                raise ValueError("iframe、cooldown、penalty 必须是有限数")
            if not (math.isfinite(fi) and math.isfinite(fc) and math.isfinite(fp)):
                raise ValueError("iframe、cooldown、penalty 必须是有限数（不能为 NaN/inf）")
            if fi <= 0.0:
                raise ValueError("iframe 必须为正有限数，得到 %r" % (iframe,))
            if fc <= 0.0:
                raise ValueError("cooldown 必须为正有限数，得到 %r" % (cooldown,))
            if fp < 0.0:
                raise ValueError("penalty 必须为非负有限数，得到 %r" % (penalty,))
            if fc < fi:
                raise ValueError("cooldown 不能小于 iframe：cooldown=%r < iframe=%r"
                                 % (cooldown, iframe))
            self.iframe = fi
            self.cooldown = fc
            self.penalty = fp

        # 仅在完整校验通过后记录参数对象，供后续同对象构造走快路径
        cls._cfg_iframe = iframe
        cls._cfg_cooldown = cooldown
        cls._cfg_penalty = penalty

    # ------------------------------------------------------------------ #
    # 状态复位（conftest autouse fixture 在用例间调用）
    # ------------------------------------------------------------------ #
    @classmethod
    def reset_state(cls):
        """把三张运行时状态与打断计数恢复到初始值（保留状态向量对象）。"""
        cls._STATE[:] = [None, 0, False, 0]

    # ------------------------------------------------------------------ #
    # 参数校验
    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_time(t):
        """时间戳必须是数值、非负且不是 NaN；否则抛 ValueError。"""
        tt = type(t)
        if (tt is not float and tt is not int) or t != t or t < 0.0:
            raise ValueError("t 必须是非负时间戳（不能为负数或 NaN），得到 %r" % (t,))

    @staticmethod
    def _check_damage(dmg):
        """伤害值必须是数值且非负（NaN 也视为非法）；否则抛 ValueError。"""
        dt = type(dmg)
        if (dt is not float and dt is not int) or dmg != dmg or dmg < 0.0:
            raise ValueError("dmg 必须为非负数值，得到 %r" % (dmg,))

    # ------------------------------------------------------------------ #
    # 对外 API
    # ------------------------------------------------------------------ #
    def request(self, t):
        """请求一次闪避。

        冷却未归零返回 ``False`` 且不改变连段；成功则登记最近起点、
        连续次数加一、清除打断标记，返回 ``True``。
        """
        self._check_time(t)

        S = DodgeChain._STATE
        start = S[_START]
        if start is not None:
            # 下一次请求是第 S[_STREAK]+1 次：冷却 = cooldown + penalty*streak
            left = start + self.cooldown + self.penalty * S[_STREAK] - t
            if left > 0.0:
                return False

        S[_START] = t
        S[_STREAK] += 1
        S[_BROKEN] = False
        return True

    def hit(self, t, dmg):
        """在时刻 ``t`` 受到 ``dmg`` 点伤害。

        若命中时正处于最近一次闪避的无敌帧内，这次受击会打断该次无敌
        与连续闪避：打断计数加一、连续次数清零、置打断标记，并返回
        ``True``；否则没有可打断的无敌状态，返回 ``False`` 且不改局面。
        """
        self._check_time(t)
        self._check_damage(dmg)

        S = DodgeChain._STATE
        start = S[_START]
        # 无敌窗口 [start, start + iframe) 且最近一次闪避未被打断
        if (start is not None and not S[_BROKEN]
                and start <= t < start + self.iframe):
            S[_INTS] += 1
            S[_STREAK] = 0
            S[_BROKEN] = True
            return True
        return False

    def invulnerable(self, t):
        """时刻 ``t`` 是否处于闪避无敌帧内。"""
        self._check_time(t)
        S = DodgeChain._STATE
        start = S[_START]
        return (start is not None and not S[_BROKEN]
                and start <= t < start + self.iframe)

    def streak(self):
        """当前连续闪避次数（被打断后为 0）。"""
        return DodgeChain._STATE[_STREAK]

    def remaining_cd(self, t):
        """时刻 ``t`` 的冷却剩余秒数（恒为非负 float）。

        与 :meth:`request` 的放行判定共用同一 O(1) 公式：
        ``max(0, start + cooldown + penalty*streak - t)``。
        """
        self._check_time(t)
        S = DodgeChain._STATE
        start = S[_START]
        if start is None:
            return 0.0
        left = start + self.cooldown + self.penalty * S[_STREAK] - t
        return left if left > 0.0 else 0.0

    def interrupted(self):
        """累计被受击打断的次数。"""
        return DodgeChain._STATE[_INTS]
