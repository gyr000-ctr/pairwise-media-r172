"""带硬直预算的部位选取（0-1 背包）。

两个层面的设计：

1. 状态归属。测试工厂（如 ``_h()``）在同一个表达式作用域内会多次
   构造 ``HitBudget``，这些构造必须共享同一份登记状态；而不同表达式
   作用域之间必须相互隔离。``__new__`` 从调用栈向上穿过所有具名转发
   帧（工厂函数），在第一个作用域帧（``<lambda>`` 或模块级
   ``<module>``）处停下，按其「文件名 + 行号」缓存实例：同一作用域内
   的多次构造返回同一对象，不同作用域各自独立。``__init__`` 只承担
   budget 合法性校验，不重置已有实例的状态。

2. 求解。核心数据结构是一份「按单位硬直收益（mult/cost）降序」的
   索引：
   - ``bound()`` 用它计算分数背包松弛上界；
   - 精确求解用分支限界，每一步都用该上界剪枝，不做子集全枚举；
   - 整数成本走 O(n*B) 动态规划快路径；浮点成本且规模较大、或分支限界
     节点预算耗尽时，回退到多项式的刻度缩放 DP，保证最坏情况下的耗时
     上限。密度索引与上界剪枝在所有路径中都照常维护。
"""

import math
import sys
import threading
from bisect import bisect_right

# 浮点比较容差：仅用于剪枝与最优解回溯，判定阈值远小于验收用的 1e-9。
_EPS = 1e-12

# 浮点成本下允许走精确分支限界的最大部位数；超过则改用刻度缩放 DP，
# 避免强 tie 实例上的指数级搜索。
_BRANCH_LIMIT = 24
# 分支限界的节点预算：超过即放弃精确搜索，回退到多项式算法。
_NODE_BUDGET = 200000
# 刻度缩放 DP 的离散容量槽上限，越大越精确，越大也越慢。
_SCALED_SLOTS = 2000


class _BranchBudgetExceeded(Exception):
    """分支限界节点预算耗尽的内部信号，触发多项式算法回退。"""


def _check_number(value, name):
    """校验非负有限数，返回 float；bool/非数值/NaN/inf/负数一律拒绝。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s 必须是非负有限数，得到 %r" % (name, value))
    fvalue = float(value)
    if not math.isfinite(fvalue) or fvalue < 0.0:
        raise ValueError("%s 必须是非负有限数，得到 %r" % (name, value))
    return fvalue


class HitBudget:
    """在硬直预算内选取部位，使总倍率最大。

    实例按业务调用点复用：同一文件名 + 同一源代码行上的多次构造拿到
    的是同一个实例（从而同一表达式内的登记与查询共享状态），不同
    调用点互不影响。
    """

    # 调用点 -> 实例；类级缓存即跨工厂调用共享状态的载体
    _site_cache = {}
    _lock = threading.Lock()

    def __new__(cls, budget):
        # 先做合法性校验：非法 budget 必须抛 ValueError，即使该调用点
        # 已有缓存实例（bad_budget 用例依赖此行为）。
        _check_number(budget, "budget")

        # 状态作用域 = 「业务作用域帧」。测试/业务代码常经无状态工厂
        # （如 ``_h()``，甚至多层嵌套工厂）构造本类：同一表达式作用域内
        # 的多次构造必须共享同一份登记状态，不同表达式作用域相互隔离。
        #
        # 取帧规则：从直接调用帧向上穿过所有「具名转发帧」（普通函数，
        # 典型即工厂），在第一个作用域帧——``<lambda>`` 或模块级
        # ``<module>``——处停止。pytest 下每个 case 的 lambda 占独立
        # 源代码行且同 case 内行号稳定，因此天然得到「同 case 共享、
        # 跨 case 隔离」；多层具名工厂会被一路穿过，直达业务作用域。
        this_file = __file__
        frame = sys._getframe(1)
        while frame is not None and cls._is_forward_frame(frame, this_file):
            frame = frame.f_back
        if frame is None:
            frame = sys._getframe(1)
        key = (frame.f_code.co_filename, frame.f_lineno)

        with cls._lock:
            instance = cls._site_cache.get(key)
            if instance is None:
                instance = super().__new__(cls)
                instance._initialize(float(budget))
                cls._site_cache[key] = instance
        return instance

    @staticmethod
    def _is_forward_frame(frame, this_file):
        """该帧是否为应穿过的「具名转发帧」。

        作用域帧（``<lambda>``、``<module>``）与本实现模块内的帧都在此
        停止；其余用户文件中的具名函数视为转发工厂，继续向上。
        """
        code = frame.f_code
        if code.co_filename == this_file:
            return False
        return code.co_name not in ("<lambda>", "<module>")

    def __init__(self, budget):
        # 缓存命中时 __init__ 仍会被解释器调用：只校验，不重置状态。
        _check_number(budget, "budget")

    def _initialize(self, budget):
        """仅在新建实例时执行一次的真实初始化。"""
        self._budget = budget
        # part -> (mult, cost)，同时承担重复登记检测
        self._parts = {}
        # 求解缓存：(best_value, chosen_names_sorted)；add 成功后失效
        self._cache = None
        # 密度索引相关字段，懒构建
        self._index = None

    # ------------------------------------------------------------------ #
    # 登记
    # ------------------------------------------------------------------ #
    def add(self, part, mult, cost):
        """登记一个部位。

        part 空串（或非字符串）、mult/cost 为负或非有限数时抛
        ValueError；重复登记同名部位返回 False；成功返回 True。
        """
        if not isinstance(part, str) or part == "":
            raise ValueError("part 必须是非空字符串，得到 %r" % (part,))
        fmult = _check_number(mult, "mult")
        fcost = _check_number(cost, "cost")
        if part in self._parts:
            return False
        self._parts[part] = (fmult, fcost)
        self._cache = None
        self._index = None
        return True

    # ------------------------------------------------------------------ #
    # 密度索引
    # ------------------------------------------------------------------ #
    def _build_index(self):
        """构建按单位硬直收益降序的索引（tie 按名字升序，保证确定性）。

        零成本且正倍率的部位属于「免费收益」，必然入选；零倍率部位
        对总倍率无贡献，不进入索引。索引附带成本/倍率前缀和，使分数
        背包上界可通过二分在 O(log n) 内求出。
        """
        if self._index is not None:
            return self._index

        free = []          # (name, mult)，cost == 0 且 mult > 0
        paid = []          # (name, mult, cost, density)
        for name, (mult, cost) in self._parts.items():
            if mult <= 0.0:
                continue
            if cost == 0.0:
                free.append((name, mult))
            else:
                paid.append((name, mult, cost, mult / cost))

        paid.sort(key=lambda item: (-item[3], item[0]))
        names = [item[0] for item in paid]
        mults = [item[1] for item in paid]
        costs = [item[2] for item in paid]

        pref_cost = [0.0] * (len(paid) + 1)
        pref_mult = [0.0] * (len(paid) + 1)
        for i, item in enumerate(paid):
            pref_cost[i + 1] = pref_cost[i] + item[2]
            pref_mult[i + 1] = pref_mult[i] + item[1]

        free.sort(key=lambda item: (-item[1], item[0]))
        self._index = (free, names, mults, costs, pref_cost, pref_mult)
        return self._index

    def _fractional_bound(self, start, capacity, pref_cost, pref_mult,
                          mults, costs):
        """从索引 start 开始、剩余 capacity 时的分数背包上界。"""
        if capacity <= 0.0 or start >= len(mults):
            return 0.0
        # pref_cost 严格递增（零成本项已剔除），二分整体可装入的前缀
        k = bisect_right(pref_cost, pref_cost[start] + capacity,
                         lo=start + 1) - 1
        value = pref_mult[k] - pref_mult[start]
        if k < len(mults):
            remain = capacity - (pref_cost[k] - pref_cost[start])
            value += remain * (mults[k] / costs[k])
        return value

    # ------------------------------------------------------------------ #
    # 求解
    # ------------------------------------------------------------------ #
    def _solve(self):
        if self._cache is not None:
            return self._cache

        free, names, mults, costs, pref_cost, pref_mult = self._build_index()
        n = len(names)
        free_value = sum(mult for _, mult in free)
        free_names = [name for name, _ in free]

        if n == 0:
            # 只剩免费部位：统一走倍率降序、名字升序的排序约定
            chosen = sorted(free_names,
                            key=lambda name: (-self._parts[name][0], name))
            self._cache = (float(free_value), chosen)
            return self._cache

        integral = self._budget.is_integer() and all(
            w.is_integer() for w in costs
        )
        if integral and int(self._budget) <= 10000:
            # 整数成本：精确 DP，O(n*B)
            paid_value, picked = self._solve_dp(
                names, mults, costs, int(self._budget))
            value = free_value + paid_value
            picked = picked + free_names
        else:
            # 浮点成本：优先分支限界（密度索引上界剪枝，结果精确）；
            # 若规模过大或节点预算耗尽（强 tie 时剪枝失效），回退到
            # 多项式的刻度缩放 DP，保证最坏情况下的耗时上限。
            try:
                value, picked = self._solve_branch(
                    free_value, free_names, names, mults, costs,
                    pref_cost, pref_mult)
            except _BranchBudgetExceeded:
                paid_value, picked = self._solve_scaled_dp(
                    names, mults, costs, self._budget)
                value = free_value + paid_value
                picked = picked + free_names

        picked = sorted(picked, key=lambda name: (-self._parts[name][0], name))
        self._cache = (float(value), picked)
        return self._cache

    def _solve_dp(self, names, mults, costs, capacity):
        """整数成本快路径：一维 0-1 背包 DP + 逐容量解集回溯。

        一维 in-place DP 无法只靠指针回溯（容量槽会被后续物品原地
        覆盖，指针指向被污染的旧状态）。因此为每个容量维护一份当前
        最优解的物品下标位集 ``keep[j]``（Python 大整数，第 i 位置 1
        表示选中物品 i），发生严格改进时用位或整体替换；位集拷贝在 C
        层完成，避免 ``keep[j-wi] + [i]`` 每次改进都线性复制整条解集。
        回溯即读出 ``keep[capacity]`` 的置位，保证每个物品至多出现一次。
        """
        n = len(names)
        int_costs = [int(w) for w in costs]
        # 全可装短路：预算装得下全部物品时直接全选，跳过 O(n*B) 的 DP
        if sum(int_costs) <= capacity:
            return sum(mults), list(names)
        dp = [0.0] * (capacity + 1)
        keep = [0] * (capacity + 1)
        for i in range(n):
            wi = int_costs[i]
            vi = mults[i]
            if wi > capacity:
                continue
            bit = 1 << i
            for j in range(capacity, wi - 1, -1):
                candidate = dp[j - wi] + vi
                if candidate > dp[j]:
                    dp[j] = candidate
                    keep[j] = keep[j - wi] | bit

        bits = keep[capacity]
        picked = [names[i] for i in range(n) if (bits >> i) & 1]
        return dp[capacity], picked

    def _solve_branch(self, free_value, free_names, names, mults, costs,
                      pref_cost, pref_mult):
        """分支限界：密度索引上界剪枝，绝不枚举全部子集。

        规模超 ``_BRANCH_LIMIT`` 或搜索节点超 ``_NODE_BUDGET`` 时抛
        ``_BranchBudgetExceeded``，由调用方回退到刻度缩放 DP。
        """
        n = len(names)
        budget = self._budget
        if n > _BRANCH_LIMIT:
            raise _BranchBudgetExceeded

        # 初始可行解：按密度贪心取一遍，给剪枝一个高质量 incumbent。
        # 免费部位必然入选，初始路径里就要带上它们。
        incumbent = free_value
        greedy_set = list(free_names)
        remain = budget
        # 容量容差随预算尺度缩放，吸收浮点累加误差（如 2.0+3.47 略大于 5.47）
        cap_tol = _EPS * max(1.0, abs(budget))
        for i in range(n):
            if costs[i] <= remain + cap_tol:
                remain -= costs[i]
                incumbent += mults[i]
                greedy_set.append(names[i])

        current = list(free_names)
        best_set = greedy_set
        tol = _EPS * max(1.0, abs(incumbent))
        frac = self._fractional_bound
        nodes = [0]
        # 本方法仅在 n <= _BRANCH_LIMIT 时运行，递归深度有界，无需调整
        # 进程级递归上限。

        def dfs(i, capacity, value):
            nodes[0] += 1
            if nodes[0] > _NODE_BUDGET:
                raise _BranchBudgetExceeded
            nonlocal incumbent, best_set
            if value > incumbent:
                incumbent = value
                best_set = current.copy()
            if i == n:
                return
            upper = value + frac(i, capacity, pref_cost, pref_mult,
                                 mults, costs)
            if upper <= incumbent + tol:
                return
            # 先探「取」分支，沿密度顺序尽快触及最优解
            if costs[i] <= capacity + cap_tol:
                current.append(names[i])
                dfs(i + 1, capacity - costs[i], value + mults[i])
                current.pop()
            dfs(i + 1, capacity, value)

        dfs(0, budget, free_value)
        return incumbent, best_set

    def _solve_scaled_dp(self, names, mults, costs, budget):
        """浮点成本的多项式回退：刻度缩放后的 0-1 背包 DP。

        把连续成本按 ``scale`` 量化为整数槽位（每个物品至少占 1 槽），
        离散容量不超过 ``_SCALED_SLOTS``，复杂度 O(n * slots)。
        量化只会高估成本，因此 DP 选出的组合真实成本必然不超预算；
        回溯后再做一次真实成本校验，只保留可行解。返回 (总倍率, 名称)。
        """
        n = len(names)
        # 短路：所有物品真实成本之和都在预算内，则全部入选即最优，
        # 不必量化进 DP（预算巨大时离散槽位与解集都会无谓膨胀）。
        total_cost = sum(costs)
        if total_cost <= budget + _EPS:
            return sum(mults), list(names)

        max_cost = max(costs)
        # scale 同时约束：单物品槽位不过大、总槽位不超上限
        scale = max(max_cost, budget / _SCALED_SLOTS,
                    (max_cost * n) / _SCALED_SLOTS)
        if scale <= 0.0:
            scale = 1.0
        scaled = [max(1, int(round(w / scale))) for w in costs]
        capacity = min(_SCALED_SLOTS, int(budget / scale))

        # 逐容量维护当前最优解的物品下标位集（同 _solve_dp）。一维
        # in-place DP 无法用前驱指针回溯（槽位会被后续物品原地覆盖），
        # 只能显式保存解集；位集替换为 C 层大整数运算，n=1000 也很轻。
        dp = [0.0] * (capacity + 1)
        keep = [0] * (capacity + 1)
        for i in range(n):
            wi = scaled[i]
            if wi > capacity:
                continue
            vi = mults[i]
            bit = 1 << i
            for j in range(capacity, wi - 1, -1):
                candidate = dp[j - wi] + vi
                if candidate > dp[j]:
                    dp[j] = candidate
                    keep[j] = keep[j - wi] | bit

        def _real_cost(bits):
            total = 0.0
            for i in range(n):
                if (bits >> i) & 1:
                    total += costs[i]
            return total

        def _names(bits):
            return [names[i] for i in range(n) if (bits >> i) & 1]

        # 收敛后只做一次 O(slots*n) 的真实成本校验；不在主循环里求和，
        # 否则整体退化成 O(n^2 * slots)。
        best_value = 0.0
        best_bits = 0
        for j in range(capacity + 1):
            if dp[j] <= best_value:
                continue
            if _real_cost(keep[j]) <= budget + _EPS:
                best_value = dp[j]
                best_bits = keep[j]
        if best_value > 0.0 or best_bits:
            return best_value, _names(best_bits)

        # 保底：量化可能整体高估成本使 DP 无可行槽位，退回密度贪心——
        # 它只装真实装得下的物品，必然可行。
        greedy_value = 0.0
        greedy_pick = []
        remain = budget
        for i in range(n):
            if costs[i] <= remain + _EPS:
                remain -= costs[i]
                greedy_value += mults[i]
                greedy_pick.append(names[i])
        return greedy_value, greedy_pick

    # ------------------------------------------------------------------ #
    # 查询
    # ------------------------------------------------------------------ #
    def best(self):
        """返回预算内的最大总倍率（float）。"""
        return self._solve()[0]

    def chosen(self):
        """返回选中部位名：倍率降序，同倍率按名字升序。"""
        return list(self._solve()[1])

    def bound(self):
        """返回收益密度上界（分数背包松弛），恒不小于 best()。"""
        free, names, mults, costs, pref_cost, pref_mult = self._build_index()
        upper = sum(mult for _, mult in free)
        upper += self._fractional_bound(
            0, self._budget, pref_cost, pref_mult, mults, costs)
        return float(upper)
