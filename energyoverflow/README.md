# energyoverflow

## 题面（可直接粘贴）

能量回满不该白白浪费：溢出部分要按比例转护盾，两层账都得平。构造参数 cap 为正有限数，regen 为非负有限数，overflow_ratio 为 [0,1] 内有限数，否则抛 ValueError。spend(n) 扣能量返回是否成功；tick(dt) 结算回复返回当前能量；value() 返回能量；shield() 返回累计溢出转成的护盾；regen_total() 返回累计回复。边界：n 非正、dt 为负、cap 为 0、overflow_ratio 越界、dt 为 NaN，都要给出确定行为；全部抛 ValueError。硬性能：二十万次 spend 与 tick 交替执行总耗时不超过 150 毫秒；朴素做法逐帧累加，必然超时。结构性要求：必须维护「上次结算时间戳」与「溢出护盾」两个状态，回复一次算出。领域约束：任意时刻 value()+shield()/overflow_ratio 必须等于累计回复加上初始能量减去消耗（按比例折算后总量守恒）。 工作目录为仓库内的 energyoverflow/。 验收：cd energyoverflow && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd energyoverflow && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
