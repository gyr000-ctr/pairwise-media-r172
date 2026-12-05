import math

import pytest

import combolock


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


G = {'idle': {'a': 'c1'}, 'c1': {'a': 'c2', 'b': 'idle'}, 'c2': {'a': 'c1'}}


def _c():
    return combolock.ComboLock(1.0, G)

CASES = [
    ("push_bool", lambda: isinstance(_c().push('a', 0.0), bool)),
    ("first_ok", lambda: _c().push('a', 0.0) is True),
    ("consumed_one", lambda: (_c().push('a', 0.0), _c().consumed('a'))[1] == 1),
    ("repeat_rejected", lambda: (_c().push('a', 0.0), _c().push('a', 0.1))[1] is False),
    ("consumed_unchanged", lambda: (_c().push('a', 0.0), _c().push('a', 0.1), _c().consumed('a'))[2] == 1),
    ("timeout_reallows", lambda: (_c().push('a', 0.0), _c().push('a', 9.0), _c().consumed('a'))[2] == 1),
    ("current", lambda: (_c().push('a', 0.0), _c().current())[1] == 'c1'),
    ("streak_one", lambda: (_c().push('a', 0.0), _c().streak())[1] == 1),
    ("unknown_input", lambda: (_c().push('a', 0.0), _c().push('zz', 0.1))[1] is False),
    ("empty_action", lambda: (_c().push('a', 0.0), _raises(lambda: _c().push('', 0.1)))[1]),
    ("time_regress", lambda: (_c().push('a', 5.0), _raises(lambda: _c().push('a', 1.0)))[1]),
    ("nan_time", lambda: (_c().push('a', 0.0), _raises(lambda: _c().push('a', float('nan'))))[1]),
    ("bad_graph", lambda: (_c().push('a', 0.0), _raises(lambda: combolock.ComboLock(1.0, {'a': {'x': 'zz'}})))[1]),
    ("bad_window", lambda: (_c().push('a', 0.0), _raises(lambda: combolock.ComboLock(0.0, G)))[1]),
    ("perf_200k", lambda: _under(lambda: [(_c().push('a', float(i) * 2.0), _c().current()) for i in range(200000)], 0.2)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
