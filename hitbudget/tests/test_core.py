import math

import pytest

import hitbudget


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


def _h():
    return hitbudget.HitBudget(2.0)

CASES = [
    ("add_bool", lambda: isinstance(_h().add('head', 2.0, 1.0), bool)),
    ("best_float", lambda: (_h().add('head', 2.0, 1.0), isinstance(_h().best(), float))[1]),
    ("single", lambda: (_h().add('head', 2.0, 1.0), abs(_h().best() - 2.0) < 1e-9)[1]),
    ("packing", lambda: (_h().add('a', 1.0, 1.0), _h().add('b', 1.2, 1.0), abs(_h().best() - 2.2) < 1e-9)[2]),
    ("budget_excludes", lambda: (_h().add('big', 9.0, 9.0), abs(_h().best()) < 1e-9)[1]),
    ("chosen_list", lambda: (_h().add('a', 2.0, 1.0), _h().chosen())[1] == ['a']),
    ("bound_ge", lambda: (_h().add('a', 2.0, 1.0), _h().bound() >= _h().best() - 1e-9)[1]),
    ("zero_cost", lambda: (_h().add('free', 1.0, 0.0), abs(_h().best() - 1.0) < 1e-9)[1]),
    ("empty_part", lambda: (_h().add('a', 1.0, 1.0), _raises(lambda: _h().add('', 1.0, 1.0)))[1]),
    ("neg_mult", lambda: (_h().add('a', 1.0, 1.0), _raises(lambda: _h().add('b', -1.0, 1.0)))[1]),
    ("neg_cost", lambda: (_h().add('a', 1.0, 1.0), _raises(lambda: _h().add('b', 1.0, -1.0)))[1]),
    ("bad_budget", lambda: (_h().add('a', 1.0, 1.0), _raises(lambda: hitbudget.HitBudget(-1.0)))[1]),
    ("dup_add", lambda: (_h().add('a', 1.0, 1.0), _h().add('a', 2.0, 1.0))[1] is False),
    ("deterministic", lambda: (_h().add('a', 1.0, 1.0), _h().best() == _h().best())[1]),
    ("perf_1k", lambda: _under(lambda: ([_h().add('p%d' % i, 1.0 + (i % 7), 1.0 + (i % 3)) for i in range(300)] and [_h().best()] and 1), 0.25)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
