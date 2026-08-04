"""Tests for Abstract Factory multi-agent kit families."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    AbstractAgentKit,
    LiveActuator,
    LiveBus,
    LiveKit,
    LiveSensor,
    Orchestrator,
    SimActuator,
    SimBus,
    SimKit,
    SimSensor,
    main,
    run_once,
)


def test_sim_kit_products_share_family() -> None:
    kit = SimKit()
    sensor, actuator, bus = kit.make_sensor(), kit.make_actuator(), kit.make_bus()
    assert isinstance(sensor, SimSensor)
    assert isinstance(actuator, SimActuator)
    assert isinstance(bus, SimBus)
    assert {sensor.family, actuator.family, bus.family} == {"sim"}


def test_live_kit_products_share_family() -> None:
    kit = LiveKit()
    sensor, actuator, bus = kit.make_sensor(), kit.make_actuator(), kit.make_bus()
    assert isinstance(sensor, LiveSensor)
    assert isinstance(actuator, LiveActuator)
    assert isinstance(bus, LiveBus)
    assert {sensor.family, actuator.family, bus.family} == {"live"}


def test_orchestrator_accepts_abstract_kit_only() -> None:
    orch = Orchestrator()
    sim = orch.build(SimKit())
    live = orch.build(LiveKit())
    assert sim.family == "sim"
    assert live.family == "live"
    assert sim.sample.startswith("sim:")
    assert live.sample.startswith("live:")
    assert "sim:actuator" in sim.action
    assert "live:actuator" in live.action
    assert "sim:bus" in sim.event
    assert "live:bus" in live.event


def test_run_once_matches_kit_family() -> None:
    assert run_once(SimKit()).family == "sim"
    assert run_once(LiveKit()).family == "live"


def test_kits_are_abstract_agent_kit() -> None:
    assert isinstance(SimKit(), AbstractAgentKit)
    assert isinstance(LiveKit(), AbstractAgentKit)


def test_mixed_family_rejected() -> None:
    """Client must refuse a broken kit that mixes product families."""

    class MixedKit(AbstractAgentKit):
        def make_sensor(self):
            return SimSensor()

        def make_actuator(self):
            return LiveActuator()

        def make_bus(self):
            return SimBus()

    with pytest.raises(ValueError, match="mixed product families"):
        Orchestrator().build(MixedKit())


def test_main_prints_both_families(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "sim: family=sim" in out
    assert "live: family=live" in out
