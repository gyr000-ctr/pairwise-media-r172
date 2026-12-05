"""一次连击能打多个部位，但每个部位吃硬直，硬直预算有限，这是带预算的选取。构造参数 budget 为非负有限数硬直预算，否则抛 ValueError。add(part, mult, cost) 登记部位并返回是否成功；best() 返回预算内最大总倍率；chosen() 返回选中部位按倍率降序、同名按名字升序；bound() 返回收益密度上界。边界：part 空串、mult 或 cost 为负、budget 为负、重复 add，都要给出确定行为；其中前三者抛 ValueError，重复 add 返回 False。硬性能：一千部位、预算一千以内求一次总耗时不超过 250 毫秒；朴素做法枚举子集，必然超时。结构性要求：必须维护「按单位硬直收益排序的索引」做上界剪枝，不得全枚举。"""


class HitBudget:
    """一次连击能打多个部位，但每个部位吃硬直，硬直预算有限，这是带预算的选取。构造参数 budget 为非负有限数硬直预算，否则抛 ValueError。add(part, mult, cost) 登记部位并返回是否成功；best() 返回预算内最大总倍率；chosen() 返回选中部位按倍率降序、同名按名字升序；bound() 返回收益密度上界。边界：part 空串、mult 或 cost 为负、budget 为负、重复 add，都要给出确定行为；其中前三者抛 ValueError，重复 add 返回 False。硬性能：一千部位、预算一千以内求一次总耗时不超过 250 毫秒；朴素做法枚举子集，必然超时。结构性要求：必须维护「按单位硬直收益排序的索引」做上界剪枝，不得全枚举。"""

    def __init__(self, budget):
        """构造"""
        raise NotImplementedError

    def add(self, part, mult, cost):
        """登记"""
        raise NotImplementedError

    def best(self):
        """最大倍率"""
        raise NotImplementedError

    def chosen(self):
        """选中部位"""
        raise NotImplementedError

    def bound(self):
        """上界"""
        raise NotImplementedError

