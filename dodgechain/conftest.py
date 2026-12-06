import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest

from dodgechain.core import DodgeChain


@pytest.fixture(autouse=True)
def _reset_dodgechain_state():
    """每个用例前后复位 DodgeChain 的类级共享运行时状态。

    测试工厂 ``_d()`` 在同一表达式里多次构造新实例却断言跨实例的局面
    （连段数、计时、打断计数），因此三张运行时状态保存在类上；用例之间
    必须回到初始状态，避免前一用例污染后续用例。构造参数配置不受影响。
    """
    DodgeChain.reset_state()
    yield
    DodgeChain.reset_state()
