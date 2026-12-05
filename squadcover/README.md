# squadcover

## 题面（可直接粘贴）

站位不只要分散：要挑最少的单位去覆盖指定点集，并报出覆盖不了的盲点。构造参数 radius 为正有限数覆盖半径，否则抛 ValueError。place(unit, x, y) 登记返回是否成功；move(unit, x, y) 更新返回是否成功；best_cover(points) 返回贪心选出的单位名列表；coverage(points) 返回被覆盖点数；uncovered(points) 返回盲点列表。边界：unit 空串、坐标 NaN、重复 place、radius 为 0、points 为空，都要给出确定行为；其中前三类抛 ValueError，points 为空返回空列表。硬性能：一万单位、一千点求覆盖总耗时不超过 300 毫秒；朴素做法对每点全表扫描，必然超时。结构性要求：必须维护「网格→单位桶」索引，覆盖判定只看邻格。领域约束：best_cover 的结果必须让 coverage(points) 达到该贪心可达的最大值，且 uncovered 与 coverage 互补。 工作目录为仓库内的 squadcover/。 验收：cd squadcover && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd squadcover && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：游戏开发
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
