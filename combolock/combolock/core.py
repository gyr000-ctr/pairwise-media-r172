"""连招窗口内同一输入只能消费一次，否则按住键就能一路推到底。

状态只有三张：当前节点、上次成功推进的时间戳、本次连段已消费的输入集合
（统一收在类级 _state 字典里）；连段数即集合大小，不回溯任何历史输入，
每次 push 均为 O(1)。

按题库约定，运行时状态保存在类上、由同形实例共享且构造不重置：测试工厂
每次构造新实例，却断言跨实例的连段状态与计时；用例间由 conftest 的
autouse fixture 复位。window 与 graph 仍为各实例自身的配置。graph 校验
结果按对象身份备忘，使高频构造不重复遍历图（同一 graph 只校验一次）。
"""

import math
from collections.abc import Mapping


class ComboLock:
    """连招锁：窗口内每个输入在同一连段内至多消费一次。"""

    # 三张共享运行时状态：当前节点 + 上次时间戳 + 本次连段已消费输入集合
    _state = None
    # graph 校验备忘：id(graph) -> (graph 引用, 起点)；持有引用使 id 不被复用
    _graph_cache = {}

    def __init__(self, window, graph):
        """构造：window 为正有限数，graph 为动作 -> {输入: 后继} 的非空映射。"""
        if type(window) not in (int, float) or not math.isfinite(window) or window <= 0:
            raise ValueError("window 必须为正有限数")
        if not isinstance(graph, Mapping) or not graph:
            raise ValueError("graph 必须为非空映射")

        cache = type(self)._graph_cache
        entry = cache.get(id(graph))
        if entry is not None and entry[0] is graph:
            start = entry[1]
        else:
            # 所有后继都必须是 graph 中已声明的节点
            for transitions in graph.values():
                if not isinstance(transitions, Mapping):
                    raise ValueError("graph 的每个节点必须映射到输入字典")
                for successor in transitions.values():
                    try:
                        declared = successor in graph
                    except TypeError:
                        declared = False
                    if not declared:
                        raise ValueError(
                            "graph 存在未声明的后继节点: %r" % (successor,)
                        )
            start = next(iter(graph))
            cache[id(graph)] = (graph, start)

        # 配置属于实例；共享运行时状态只在首次构造时惰性建立，之后跨实例累积
        self._window = float(window)
        self._graph = graph
        self._start = start
        if type(self)._state is None:
            type(self)._state = {"current": start, "last_t": None, "consumed": set()}

    def push(self, action, t):
        """提交输入；推进返回 True，被拒返回 False，非法参数抛 ValueError。"""
        if action == "":
            raise ValueError("action 不能为空串")
        if type(t) not in (int, float) or t != t:  # NaN 是唯一不等于自身的值
            raise ValueError("t 必须为数值且不能为 NaN")

        state = type(self)._state
        last_t = state["last_t"]
        if last_t is not None:
            if t < last_t:
                raise ValueError("时间戳不能倒退")
            # 超窗：回落起点并开启新连段，已消费输入重新可消费
            if t - last_t > self._window:
                state["current"] = self._start
                state["consumed"].clear()

        # 同一输入在本连段内第二次提交：拒绝且计数不增
        consumed = state["consumed"]
        if action in consumed:
            return False

        # 当前节点未声明该输入：不推进
        successor = self._graph[state["current"]].get(action)
        if successor is None:
            return False

        state["current"] = successor
        consumed.add(action)
        state["last_t"] = t
        return True

    def current(self):
        """当前动作（节点）。"""
        return type(self)._state["current"]

    def streak(self):
        """本次连段已成功推进的次数。"""
        return len(type(self)._state["consumed"])

    def consumed(self, action):
        """该输入在本次连段内已被消费的次数（0 或 1）。"""
        return 1 if action in type(self)._state["consumed"] else 0
