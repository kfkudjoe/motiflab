"""Tests for Template Method — mission skeleton + overridable hooks."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/template-method/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    MissionRun,
    ReconMission,
    StrikeMission,
    main,
)


def test_template_order_plan_equip_execute_debrief() -> None:
    """
    Template method must invoke hooks in fixed order:
    plan → equip → execute → debrief.
    """
    calls: list[str] = []

    class InstrumentedRecon(ReconMission):
        def plan(self) -> None:
            calls.append("plan")
            super().plan()

        def equip(self) -> None:
            calls.append("equip")
            super().equip()

        def execute(self) -> str:
            calls.append("execute")
            return super().execute()

        def debrief(self, result: str) -> None:
            calls.append("debrief")
            super().debrief(result)

    mission = InstrumentedRecon("hook-order")
    result = mission.run()

    assert calls == ["plan", "equip", "execute", "debrief"]
    assert result.startswith("[recon]")
    assert mission.log == [
        "plan:hook-order",
        "equip:optics+sigint",
        "execute:recon",
        "debrief:intel-packet:hook-order",
    ]


def test_concrete_missions_specialize_steps() -> None:
    """Concrete classes override different hooks; results and logs diverge."""
    recon = ReconMission("alpha")
    strike = StrikeMission("beta")

    recon_result = recon.run()
    strike_result = strike.run()

    assert recon_result.startswith("[recon]")
    assert strike_result.startswith("[strike]")
    assert recon_result != strike_result

    assert "equip:optics+sigint" in recon.log
    assert "equip:ordnance+designator" in strike.log
    assert "plan:roe-check:beta" in strike.log
    assert "debrief:bda:beta" in strike.log
    assert "debrief:intel-packet:alpha" in recon.log


def test_mission_run_is_abstract_without_execute() -> None:
    """MissionRun cannot be instantiated without implementing execute()."""
    with pytest.raises(TypeError):
        MissionRun("no-execute")  # type: ignore[abstract]


def test_default_plan_and_debrief_hooks() -> None:
    """
    Base plan/debrief defaults remain available when a subclass only
    overrides execute (minimal concrete class).
    """

    class MinimalMission(MissionRun):
        def execute(self) -> str:
            self.log.append("execute:minimal")
            return "[minimal] done"

    m = MinimalMission("gamma")
    assert m.run() == "[minimal] done"
    assert m.log == [
        "plan:gamma",
        "equip:standard",
        "execute:minimal",
        "debrief:[minimal] done",
    ]


def test_subclasses_are_mission_runs() -> None:
    assert isinstance(ReconMission("x"), MissionRun)
    assert isinstance(StrikeMission("y"), MissionRun)


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Template Method ≠ Strategy" in out
    assert "ReconMission:" in out
    assert "StrikeMission:" in out
    assert "OK: template-method demo" in out
