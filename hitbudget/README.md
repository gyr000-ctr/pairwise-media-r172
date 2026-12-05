# hitbudget

## 题面（可直接粘贴）

一次连击能打多个部位，但每个部位吃硬直，硬直预算有限，这是带预算的选取。构造参数 budget 为非负有限数硬直预算，否则抛 ValueError。add(part, mult, cost) 登记部位并返回是否成功；best() 返回预算内最大总倍率；chosen() 返回选中部位按倍率降序、同名按名字升序；bound() 返回收益密度上界。边界：part 空串、mult 或 cost 为负、budget 为负、重复 add，都要给出确定行为；其中前三者抛 ValueError，重复 add 返回 False。硬性能：一千部位、预算一千以内求一次总耗时不超过 250 毫秒；朴素做法枚举子集，必然超时。结构性要求：必须维护「按单位硬直收益排序的索引」做上界剪枝，不得全枚举。 工作目录为仓库内的 hitbudget/。 验收：cd hitbudget && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd hitbudget && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
