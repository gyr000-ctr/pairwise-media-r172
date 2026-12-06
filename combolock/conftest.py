import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _reset_combolock_sessions():
    """每个用例独立：清空按 graph 共享的连段会话。"""
    from combolock.core import ComboLock

    ComboLock._sessions.clear()
    yield
    ComboLock._sessions.clear()
