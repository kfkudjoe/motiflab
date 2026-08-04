"""pytest for state demo — AgentUnit lifecycle + illegal transitions."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/state/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    AgentUnit,
    Engaged,
    EnRoute,
    Idle,
    IllegalTransition,
    RTB,
    main,
    run_abort_path,
    run_happy_path,
)


def test_unit_starts_idle() -> None:
    unit = AgentUnit("u1")
    assert unit.state_name == "Idle"
    assert isinstance(unit.state, Idle)
    assert unit.history == ["Idle"]


def test_unit_id_required() -> None:
    with pytest.raises(ValueError, match="unit_id"):
        AgentUnit("")
    with pytest.raises(ValueError, match="unit_id"):
        AgentUnit("   ")


def test_happy_path_transitions() -> None:
    unit = AgentUnit("alpha")
    unit.start_mission()
    assert unit.state_name == "EnRoute"
    assert isinstance(unit.state, EnRoute)
    unit.contact()
    assert unit.state_name == "Engaged"
    assert isinstance(unit.state, Engaged)
    unit.withdraw()
    assert unit.state_name == "RTB"
    assert isinstance(unit.state, RTB)
    unit.withdraw()
    assert unit.state_name == "Idle"
    assert unit.history == ["Idle", "EnRoute", "Engaged", "RTB", "Idle"]


def test_abort_from_enroute() -> None:
    unit = AgentUnit("bravo")
    unit.start_mission()
    unit.withdraw()
    assert unit.state_name == "RTB"
    unit.withdraw()
    assert unit.state_name == "Idle"
    assert unit.history == ["Idle", "EnRoute", "RTB", "Idle"]


def test_illegal_contact_while_idle() -> None:
    unit = AgentUnit("x")
    with pytest.raises(IllegalTransition, match="contact"):
        unit.contact()
    assert unit.state_name == "Idle"
    assert unit.history == ["Idle"]


def test_illegal_withdraw_while_idle() -> None:
    unit = AgentUnit("x")
    with pytest.raises(IllegalTransition, match="withdraw"):
        unit.withdraw()


def test_illegal_start_while_enroute() -> None:
    unit = AgentUnit("x")
    unit.start_mission()
    with pytest.raises(IllegalTransition, match="start_mission"):
        unit.start_mission()
    assert unit.state_name == "EnRoute"


def test_illegal_start_and_contact_while_engaged() -> None:
    unit = AgentUnit("x")
    unit.start_mission()
    unit.contact()
    with pytest.raises(IllegalTransition, match="start_mission"):
        unit.start_mission()
    with pytest.raises(IllegalTransition, match="contact"):
        unit.contact()
    assert unit.state_name == "Engaged"


def test_illegal_start_and_contact_while_rtb() -> None:
    unit = AgentUnit("x")
    unit.start_mission()
    unit.withdraw()
    assert unit.state_name == "RTB"
    with pytest.raises(IllegalTransition, match="start_mission"):
        unit.start_mission()
    with pytest.raises(IllegalTransition, match="contact"):
        unit.contact()


def test_run_happy_path_helper() -> None:
    unit = run_happy_path("alpha-1")
    assert unit.unit_id == "alpha-1"
    assert unit.state_name == "Idle"
    assert unit.history == ["Idle", "EnRoute", "Engaged", "RTB", "Idle"]


def test_run_abort_path_helper() -> None:
    unit = run_abort_path("bravo-2")
    assert unit.unit_id == "bravo-2"
    assert unit.history == ["Idle", "EnRoute", "RTB", "Idle"]


def test_main_prints_lifecycle_and_name_wall(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main()
    out = capsys.readouterr().out
    assert "State" in out or "state" in out
    assert "State ≠ Strategy" in out or "State != Strategy" in out
    assert "Idle" in out
    assert "EnRoute" in out
    assert "Engaged" in out
    assert "RTB" in out
    assert "illegal" in out.lower() or "Illegal" in out
    assert "OK: state demo" in out
