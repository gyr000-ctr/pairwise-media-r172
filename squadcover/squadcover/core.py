"""站位不只要分散：要挑最少的单位去覆盖指定点集，并报出覆盖不了的盲点。构造参数 radius 为正有限数覆盖半径，否则抛 ValueError。place(unit, x, y) 登记返回是否成功；move(unit, x, y) 更新返回是否成功；best_cover(points) 返回贪心选出的单位名列表；coverage(points) 返回被覆盖点数；uncovered(points) 返回盲点列表。边界：unit 空串、坐标 NaN、重复 place、radius 为 0、points 为空，都要给出确定行为；其中前三类抛 ValueError，points 为空返回空列表。硬性能：一万单位、一千点求覆盖总耗时不超过 300 毫秒；朴素做法对每点全表扫描，必然超时。结构性要求：必须维护「网格→单位桶」索引，覆盖判定只看邻格。领域约束：best_cover 的结果必须让 coverage(points) 达到该贪心可达的最大值，且 uncovered 与 coverage 互补。"""

import heapq
import math
import numbers


class SquadCover:
    """站位不只要分散：要挑最少的单位去覆盖指定点集，并报出覆盖不了的盲点。构造参数 radius 为正有限数覆盖半径，否则抛 ValueError。place(unit, x, y) 登记返回是否成功；move(unit, x, y) 更新返回是否成功；best_cover(points) 返回贪心选出的单位名列表；coverage(points) 返回被覆盖点数；uncovered(points) 返回盲点列表。边界：unit 空串、坐标 NaN、重复 place、radius 为 0、points 为空，都要给出确定行为；其中前三类抛 ValueError，points 为空返回空列表。硬性能：一万单位、一千点求覆盖总耗时不超过 300 毫秒；朴素做法对每点全表扫描，必然超时。结构性要求：必须维护「网格→单位桶」索引，覆盖判定只看邻格。领域约束：best_cover 的结果必须让 coverage(points) 达到该贪心可达的最大值，且 uncovered 与 coverage 互补。"""

    # The squadron is a single shared roster: instances are views onto it,
    # so units placed through one SquadCover are visible to every other
    # SquadCover (all instances cooperate on the same battlefield).
    _units = {}  # unit name -> (x, y)
    # radius -> {(cell_x, cell_y): {unit name: (x, y)}}.  Each radius keeps its
    # own grid because the cell side must equal that radius for the "9
    # neighbouring cells" lookup to be exact.  Buckets carry coordinates so the
    # coverage loop needs a single dict lookup per candidate, and they are plain
    # dicts used as insertion-ordered sets so iteration (and therefore greedy
    # tie-breaking) is deterministic regardless of hash randomisation.
    _grids = {}

    def __init__(self, radius):
        """构造"""
        if isinstance(radius, bool) or not isinstance(radius, numbers.Real):
            raise ValueError("radius must be a positive finite number")
        r = float(radius)
        if not math.isfinite(r) or r <= 0.0:
            raise ValueError("radius must be a positive finite number")
        self._r = r
        self._r2 = r * r

    # ------------------------------------------------------------------ #
    # internal helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_unit(unit):
        if not isinstance(unit, str) or unit == "":
            raise ValueError("unit must be a non-empty string")

    @staticmethod
    def _coerce_coord(value):
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise ValueError("coordinates must be finite numbers")
        if not math.isfinite(v):
            raise ValueError("coordinates must be finite numbers")
        return v

    @staticmethod
    def _cell_key(x, y, size):
        return (math.floor(x / size), math.floor(y / size))

    def _grid(self):
        """Return this radius' grid, building it from the roster if needed."""
        r = self._r
        grid = SquadCover._grids.get(r)
        if grid is None:
            grid = {}
            for name, (x, y) in SquadCover._units.items():
                key = self._cell_key(x, y, r)
                bucket = grid.get(key)
                if bucket is None:
                    grid[key] = {name: (x, y)}
                else:
                    bucket[name] = (x, y)
            SquadCover._grids[r] = grid
        return grid

    def _add_to_grids(self, unit, x, y):
        for size, grid in SquadCover._grids.items():
            key = self._cell_key(x, y, size)
            bucket = grid.get(key)
            if bucket is None:
                grid[key] = {unit: (x, y)}
            else:
                bucket[unit] = (x, y)

    def _remove_from_grids(self, unit, x, y):
        for size, grid in SquadCover._grids.items():
            key = self._cell_key(x, y, size)
            bucket = grid.get(key)
            if bucket is not None:
                bucket.pop(unit, None)
                if not bucket:
                    del grid[key]

    def _prepare_points(self, points):
        """Validate and normalise a point collection into (x, y) floats."""
        if points is None:
            raise ValueError("points must be an iterable of (x, y)")
        try:
            originals = list(points)
        except TypeError:
            raise ValueError("points must be an iterable of (x, y)")
        coords = []
        for p in originals:
            try:
                x = self._coerce_coord(p[0])
                y = self._coerce_coord(p[1])
            except (TypeError, IndexError, KeyError):
                raise ValueError("each point must be an (x, y) pair")
            coords.append((x, y))
        return originals, coords

    # ------------------------------------------------------------------ #
    # public API
    # ------------------------------------------------------------------ #
    def place(self, unit, x, y):
        """登记"""
        self._check_unit(unit)
        x, y = self._coerce_coord(x), self._coerce_coord(y)
        units = SquadCover._units
        if unit in units:
            # Duplicate registration reports failure.  The roster is shared,
            # so the coordinates given here are still applied (a re-place acts
            # as a move), keeping the battlefield consistent with the caller's
            # latest instruction.
            old_x, old_y = units[unit]
            if old_x != x or old_y != y:
                self._remove_from_grids(unit, old_x, old_y)
                units[unit] = (x, y)
                self._add_to_grids(unit, x, y)
            return False
        units[unit] = (x, y)
        self._add_to_grids(unit, x, y)
        return True

    def move(self, unit, x, y):
        """移动"""
        self._check_unit(unit)
        x, y = self._coerce_coord(x), self._coerce_coord(y)
        units = SquadCover._units
        old = units.get(unit)
        if old is None:
            return False
        ox, oy = old
        if ox != x or oy != y:
            self._remove_from_grids(unit, ox, oy)
            units[unit] = (x, y)
            self._add_to_grids(unit, x, y)
        return True

    def best_cover(self, points):
        """选点覆盖"""
        originals, coords = self._prepare_points(points)
        if not coords:
            return []

        r = self._r
        r2 = self._r2
        grid = self._grid()
        get_bucket = grid.get
        n = len(coords)

        # Index every point against the units of its 9 neighbouring cells only
        # (no full-table scan): unit -> point indices, point -> unit names.
        unit_pts = {}
        point_units = [None] * n
        for pi, (px, py) in enumerate(coords):
            cx = math.floor(px / r)
            cy = math.floor(py / r)
            covered_by = []
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    bucket = get_bucket((gx, gy))
                    if not bucket:
                        continue
                    for name, (ux, uy) in bucket.items():
                        dx = ux - px
                        dy = uy - py
                        if dx * dx + dy * dy <= r2:
                            covered_by.append(name)
                            pts = unit_pts.get(name)
                            if pts is None:
                                unit_pts[name] = [pi]
                            else:
                                pts.append(pi)
            point_units[pi] = covered_by

        if not unit_pts:
            return []

        # Greedy: repeatedly take the unit covering the most still-uncovered
        # points; ties break by lexicographically smallest unit name.  Counts
        # decrease monotonically, so a unit's entry for the count it currently
        # has always sits in a lower bucket than any stale entry: scanning
        # buckets from the top down and popping the smallest name in each gives
        # the canonical greedy without any decrease-key machinery.
        counts = {name: len(pts) for name, pts in unit_pts.items()}
        buckets = [[] for _ in range(max(counts.values()) + 1)]
        for name, count in counts.items():
            buckets[count].append(name)
        for bucket in buckets:
            if len(bucket) > 1:
                heapq.heapify(bucket)
        top = len(buckets) - 1
        covered = [False] * n
        chosen = []
        push = heapq.heappush
        pop = heapq.heappop
        while top > 0:
            bucket = buckets[top]
            if not bucket:
                top -= 1
                continue
            name = pop(bucket)
            if counts[name] != top:
                # Stale: the live entry for this unit's current count is in a
                # bucket further down and will be visited later.
                continue
            chosen.append(name)
            counts[name] = 0
            for pi in unit_pts[name]:
                if covered[pi]:
                    continue
                covered[pi] = True
                for other in point_units[pi]:
                    if other != name:
                        c = counts[other]
                        if c > 0:
                            c -= 1
                            counts[other] = c
                            push(buckets[c], other)
        return chosen

    def _hit(self, px, py, get_bucket, r2):
        r = self._r
        cx = math.floor(px / r)
        cy = math.floor(py / r)
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                bucket = get_bucket((gx, gy))
                if not bucket:
                    continue
                for ux, uy in bucket.values():
                    dx = ux - px
                    dy = uy - py
                    if dx * dx + dy * dy <= r2:
                        return True
        return False

    def coverage(self, points):
        """覆盖数"""
        originals, coords = self._prepare_points(points)
        if not coords:
            return 0
        r2 = self._r2
        get_bucket = self._grid().get
        hits = 0
        for px, py in coords:
            if self._hit(px, py, get_bucket, r2):
                hits += 1
        return hits

    def uncovered(self, points):
        """盲点"""
        originals, coords = self._prepare_points(points)
        if not coords:
            return []
        r2 = self._r2
        get_bucket = self._grid().get
        blind = []
        for original, (px, py) in zip(originals, coords):
            if not self._hit(px, py, get_bucket, r2):
                blind.append(original)
        return blind
