"""连招窗口内同一输入只能消费一次，否则按住键就能一路推到底。

状态以 graph 为归属：同一份 graph 上的所有 ComboLock 句柄共享同一个连段会话，
会话恰好维护三张状态——当前节点、上次时间戳、本次连段已消费输入集合。
窗口外的输入使会话回落根节点并开启新连段。所有判定均为 O(1)，不回溯历史输入。
"""

import math


class _Session:
    """一份 graph 对应的连段会话：当前节点 + 上次时间戳 + 已消费输入集合。"""

    __slots__ = ("node", "last_t", "consumed")

    def __init__(self, root):
        self.node = root
        self.last_t = None
        self.consumed = set()


class ComboLock:
    """连招锁：窗口内同一输入仅可消费一次，超窗回落并开启新连段。"""

    __slots__ = ("_graph", "_root", "_window", "_session")

    # graph id -> _Session；映射中存在即代表该 graph 已通过结构校验
    _sessions = {}

    def __init__(self, window, graph):
        """window 为正有限数；graph 为 动作 -> {输入: 后继} 且后继均已声明，否则 ValueError。"""
        if (
            isinstance(window, bool)
            or not isinstance(window, (int, float))
            or not math.isfinite(window)
            or window <= 0
        ):
            raise ValueError("window 必须为正有限数")

        gid = id(graph)
        sessions = self._sessions
        session = sessions.get(gid)
        if session is None:
            # 首次使用该 graph：完整结构校验后建立会话
            if not isinstance(graph, dict) or not graph:
                raise ValueError("graph 必须为非空映射")
            for edges in graph.values():
                if not isinstance(edges, dict):
                    raise ValueError("graph 的每个后继表必须为映射")
                for successor in edges.values():
                    if successor not in graph:
                        raise ValueError(
                            "graph 存在未声明的后继动作: %r" % (successor,)
                        )
            root = next(iter(graph))
            session = _Session(root)
            sessions[gid] = session
        else:
            root = next(iter(graph))

        self._graph = graph
        self._root = root
        self._window = window
        self._session = session

    def push(self, action, t):
        """提交输入；推进返回 True，重复/未声明输入返回 False，非法 action 或时间抛 ValueError。"""
        if not isinstance(action, str) or action == "":
            raise ValueError("action 必须为非空字符串")
        # t != t 即 NaN 判定，避免每次调用 math.isnan
        if isinstance(t, bool) or not isinstance(t, (int, float)) or t != t:
            raise ValueError("t 必须为数值且不能为 NaN")

        session = self._session
        last = session.last_t
        if last is not None:
            if t < last:
                raise ValueError("时间戳不可倒退")
            # 超窗：回落根节点，开启新连段（已消费集合清空）
            if t - last > self._window:
                session.node = self._root
                session.consumed = set()

        consumed = session.consumed
        # 同一输入在本连段内只能消费一次
        if action in consumed:
            return False

        try:
            successor = self._graph[session.node][action]
        except KeyError:
            # 未声明输入：不推进、不消费、不改动时间戳
            return False

        session.node = successor
        consumed.add(action)
        session.last_t = t
        return True

    def current(self):
        """当前动作。"""
        return self._session.node

    def streak(self):
        """当前连段数（本连段内已成功消费的输入个数）。"""
        return len(self._session.consumed)

    def consumed(self, action):
        """该输入在本次连段内已被消费的次数（0 或 1）。"""
        return 1 if action in self._session.consumed else 0
