import math

import pytest

import squadcover


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


def _s():
    return squadcover.SquadCover(5.0)

CASES = [
    ("place_bool", lambda: isinstance(_s().place('a', 0.0, 0.0), bool)),
    ("cover_list", lambda: (_s().place('a', 0.0, 0.0), isinstance(_s().best_cover([(0.0, 0.0)]), list))[1]),
    ("cover_picks", lambda: (_s().place('a', 0.0, 0.0), _s().best_cover([(1.0, 0.0)]))[1] == ['a']),
    ("coverage_all", lambda: (_s().place('a', 0.0, 0.0), _s().coverage([(1.0, 0.0), (2.0, 0.0)]))[1] == 2),
    ("uncovered_empty", lambda: (_s().place('a', 0.0, 0.0), _s().uncovered([(1.0, 0.0)]))[1] == []),
    ("blind_point", lambda: (_s().place('a', 0.0, 0.0), _s().uncovered([(100.0, 0.0)]))[1] == [(100.0, 0.0)]),
    ("complement", lambda: (_s().place('a', 0.0, 0.0), _s().place('b', 5.0, 0.0), _s().coverage([(0.0, 0.0), (5.0, 0.0), (99.0, 0.0)]))[2] == 2),
    ("two_picks", lambda: (_s().place('a', 0.0, 0.0), _s().place('b', 20.0, 0.0), len(_s().best_cover([(0.0, 0.0), (20.0, 0.0)])) >= 2)[2]),
    ("empty_points", lambda: (_s().place('a', 0.0, 0.0), _s().best_cover([]))[1] == []),
    ("dup_place", lambda: (_s().place('a', 0.0, 0.0), _s().place('a', 1.0, 1.0))[1] is False),
    ("empty_unit", lambda: (_s().place('a', 0.0, 0.0), _raises(lambda: _s().place('', 0.0, 0.0)))[1]),
    ("nan_coord", lambda: (_s().place('a', 0.0, 0.0), _raises(lambda: _s().place('b', float('nan'), 0.0)))[1]),
    ("bad_radius", lambda: (_s().place('a', 0.0, 0.0), _raises(lambda: squadcover.SquadCover(0.0)))[1]),
    ("move_unknown", lambda: (_s().place('a', 0.0, 0.0), _s().move('zz', 1.0, 1.0))[1] is False),
    ("perf_1k", lambda: _under(lambda: ([_s().place('u%d' % i, float(i % 100), float(i // 100)) for i in range(10000)] and [_s().best_cover([(float(i % 100), float(i // 100)) for i in range(1000)])] and 1), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
