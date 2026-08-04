"""Tests for Facade demo — MissionControl door vs direct subsystem wiring."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    CommsBus,
    MissionControl,
    Planner,
    ReconReport,
    SensorNet,
    main,
)


def test_launch_recon_returns_coordinated_report() -> None:
    mc = MissionControl()
    report = mc.launch_recon("relay node B7")
    assert isinstance(report, ReconReport)
    assert report.objective == "relay node B7"
    assert report.mission_id.startswith("recon-")
    assert report.waypoints == (
        "INGRESS-relay-node-b7",
        "OVERWATCH-relay-node-b7",
        "EGRESS-relay-node-b7",
    )
    assert report.channel.startswith("ch-")
    assert "eo-ir@" in report.sensor_reading
    assert "RECON-OK" in report.status_tx
    assert report.channel in report.status_tx


def test_launch_recon_rejects_empty_objective() -> None:
    mc = MissionControl()
    with pytest.raises(ValueError, match="objective"):
        mc.launch_recon("")
    with pytest.raises(ValueError, match="objective"):
        mc.launch_recon("   ")


def test_report_is_immutable() -> None:
    report = MissionControl().launch_recon("obj-a")
    with pytest.raises(Exception):
        report.objective = "mutated"  # type: ignore[misc]


def test_facade_uses_injected_subsystems() -> None:
    """Optional injection proves coordination path; client still only calls facade."""

    class TrackingPlanner(Planner):
        def __init__(self) -> None:
            self.calls: list[str] = []

        def draft_route(self, objective: str) -> tuple[str, ...]:
            self.calls.append(objective)
            return ("WP-1", "WP-2")

    class TrackingBus(CommsBus):
        def __init__(self) -> None:
            self.opened: list[str] = []
            self.sent: list[tuple[str, str]] = []

        def open_channel(self, mission_id: str) -> str:
            self.opened.append(mission_id)
            return f"ch-{mission_id}"

        def transmit(self, channel: str, payload: str) -> str:
            self.sent.append((channel, payload))
            return f"{channel}|{payload}"

    class TrackingSensors(SensorNet):
        def __init__(self) -> None:
            super().__init__()
            self.armed: list[str] = []
            self.samples = 0

        def arm(self, objective: str) -> str:
            self.armed.append(objective)
            return super().arm(objective)

        def sample(self) -> str:
            self.samples += 1
            return super().sample()

    planner = TrackingPlanner()
    bus = TrackingBus()
    sensors = TrackingSensors()
    mc = MissionControl(planner=planner, bus=bus, sensors=sensors)
    report = mc.launch_recon("tracked-obj")

    assert planner.calls == ["tracked-obj"]
    assert len(bus.opened) == 1
    assert bus.opened[0] == report.mission_id
    assert sensors.armed == ["tracked-obj"]
    assert sensors.samples == 1
    assert report.waypoints == ("WP-1", "WP-2")
    assert len(bus.sent) == 1


def test_subsystems_exist_but_client_path_is_facade_only() -> None:
    """
    Name wall support: subsystems are real collaborators, not adapters.
    Direct use works in isolation; the *client* path is still one door.
    """
    route = Planner().draft_route("solo")
    assert route[0].startswith("INGRESS-")
    ch = CommsBus().open_channel("m1")
    assert ch == "ch-m1"
    net = SensorNet()
    net.arm("solo")
    assert "solo" in net.sample()

    # Client surface for the pattern: MissionControl.launch_recon only.
    import inspect

    assert hasattr(MissionControl, "launch_recon")
    sig = inspect.signature(MissionControl.launch_recon)
    # client passes objective only — no subsystem args on the door
    assert list(sig.parameters) == ["self", "objective"]


def test_sensor_net_requires_arm_before_sample() -> None:
    with pytest.raises(RuntimeError, match="arm"):
        SensorNet().sample()


def test_main_prints_facade_path(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Facade" in out or "facade" in out
    assert "Name wall" in out
    assert "report:" in out
    assert "MissionControl.launch_recon" in out
    assert "OK: facade demo" in out
