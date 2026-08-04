"""pytest for singleton demo — classic ProcessEventBus + when-not ExplicitBus."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    Agent,
    ExplicitBus,
    ProcessEventBus,
    run_singleton_path,
    run_when_not_path,
)


@pytest.fixture(autouse=True)
def _reset_process_bus():
    ProcessEventBus._reset_for_tests()
    yield
    ProcessEventBus._reset_for_tests()


def test_get_instance_returns_same_object():
    a = ProcessEventBus.get_instance()
    b = ProcessEventBus.get_instance()
    assert a is b


def test_direct_construct_after_instance_raises():
    ProcessEventBus.get_instance()
    with pytest.raises(RuntimeError, match="get_instance"):
        ProcessEventBus()


def test_singleton_path_agents_share_traffic():
    alpha_inbox, beta_inbox = run_singleton_path()
    assert alpha_inbox == ["alpha:singleton-shared"]
    assert beta_inbox == ["alpha:singleton-shared"]


def test_when_not_separate_buses_no_cross_talk():
    """
    When-not teaching point: inject ExplicitBus at composition root.
    Two agent groups with distinct buses must not share traffic.
    """
    a1_i, a2_i, b1_i, b2_i = run_when_not_path()
    assert a1_i == ["a1:only-on-bus-a"]
    assert a2_i == ["a1:only-on-bus-a"]
    assert b1_i == ["b1:only-on-bus-b"]
    assert b2_i == ["b1:only-on-bus-b"]
    # Cross-bus isolation
    assert "only-on-bus-b" not in "".join(a1_i + a2_i)
    assert "only-on-bus-a" not in "".join(b1_i + b2_i)


def test_explicit_bus_instances_are_independent():
    bus_x = ExplicitBus()
    bus_y = ExplicitBus()
    ax = Agent("ax", bus_x)
    ay = Agent("ay", bus_y)
    ax.listen("t")
    ay.listen("t")
    ax.announce("t", "x-only")
    assert ax.inbox == ["ax:x-only"]
    assert ay.inbox == []
