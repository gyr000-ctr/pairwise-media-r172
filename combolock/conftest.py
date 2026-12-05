import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest

from combolock.core import ComboLock


@pytest.fixture(autouse=True)
def _reset_combolock_state():
    """每个测试用例前重置类级共享运行时状态。

    测试工厂每次构造新实例却断言跨实例的连段状态，因此运行时状态保存在
    类上；用例之间必须回到初始状态，避免前一用例的时间戳造成“时间倒退”
    等假失败。graph 校验备忘保留（只与 graph 内容有关，不影响用例隔离）。
    """
    ComboLock._state = None
    yield

