import math

import pytest

import dodgechain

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


def _d():
    return dodgechain.DodgeChain(0.3, 1.0, 0.5)

CASES = [
    ('request_bool', lambda: isinstance(_d().request(0.0), bool)),
    ('first_ok', lambda: _d().request(0.0) is True),
    ('streak_one', lambda: (_d().request(0.0), _d().streak())[1] == 1),
    ('second_delayed', lambda: (_d().request(0.0), _d().request(1.1))[1] is False),
    ('second_ok_later', lambda: (_d().request(0.0), _d().request(1.6))[1] is True),
    ('streak_grows', lambda: (_d().request(0.0), _d().request(1.6), _d().streak())[2] == 2),
    ('penalty_applied', lambda: (_d().request(0.0), _d().request(1.6), _d().remaining_cd(2.0))[2] > 0.0),
    ('invuln_inside', lambda: (_d().request(0.0), _d().invulnerable(0.2))[1] is True),
    ('hit_interrupts', lambda: (_d().request(0.0), _d().hit(0.1, 5.0))[1] is True),
    ('streak_reset', lambda: (_d().request(0.0), _d().request(1.6), _d().hit(1.7, 1.0), _d().streak())[3] == 0),
    ('interrupted_count', lambda: (_d().request(0.0), _d().hit(0.1, 5.0), _d().interrupted())[2] == 1),
    ('neg_time', lambda: (_d().request(0.0), _raises(lambda: _d().request(-1.0)))[1]),
    ('bad_order', lambda: (_d().request(0.0), _raises(lambda: dodgechain.DodgeChain(2.0, 1.0, 0.5)))[1]),
    ('bad_penalty', lambda: (_d().request(0.0), _raises(lambda: dodgechain.DodgeChain(0.3, 1.0, -1.0)))[1]),
    ('perf_200k', lambda: _under(lambda: [(_d().request(float(i) * 3.0), _d().hit(float(i) * 3.0 + 0.1, 1.0)) for i in range(200000)], 0.2)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
