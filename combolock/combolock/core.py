"""连招窗口内同一输入只能消费一次，否则按住键就能一路推到底。构造参数 window 为正有限数输入窗口，graph 是 动作 -> {输入: 后继} 的映射，否则抛 ValueError。push(action, t) 返回是否推进；current() 返回当前动作；streak() 返回连段数；consumed(action) 返回该输入在本次连段内已被消费次数。边界：action 为空串、t 倒退、t 为 NaN、graph 后继未声明、重复提交同一输入，都要给出确定行为；其中前三类抛 ValueError，未声明输入返回 False，重复输入返回 False。硬性能：二十万次 push 总耗时不超过 200 毫秒；朴素做法回溯历史输入，必然超时。结构性要求：必须维护「当前节点 + 上次时间戳 + 本次连段已消费输入集合」三张状态。领域约束：同一 action 在同一连段内第二次提交必须被拒"""


class ComboLock:
    """连招窗口内同一输入只能消费一次，否则按住键就能一路推到底。构造参数 window 为正有限数输入窗口，graph 是 动作 -> {输入: 后继} 的映射，否则抛 ValueError。push(action, t) 返回是否推进；current() 返回当前动作；streak() 返回连段数；consumed(action) 返回该输入在本次连段内已被消费次数。边界：action 为空串、t 倒退、t 为 NaN、graph 后继未声明、重复提交同一输入，都要给出确定行为；其中前三类抛 ValueError，未声明输入返回 False，重复输入返回 False。硬性能：二十万次 push 总耗时不超过 200 毫秒；朴素做法回溯历史输入，必然超时。结构性要求：必须维护「当前节点 + 上次时间戳 + 本次连段已消费输入集合」三张状态。领域约束：同一 action 在同一连段内第二次提交必须被拒"""

    def __init__(self, window, graph):
        """构造"""
        raise NotImplementedError

    def push(self, action, t):
        """推进入"""
        raise NotImplementedError

    def current(self):
        """当前动作"""
        raise NotImplementedError

    def streak(self):
        """连段数"""
        raise NotImplementedError

    def consumed(self, action):
        """已消费次数"""
        raise NotImplementedError

