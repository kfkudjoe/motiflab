"""Tests for Mediator demo — OpsHub routes; colleagues never peer-mesh."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    AgentColleague,
    Logistics,
    OpsHub,
    Scout,
    Striker,
    build_ops_cell,
    main,
)


def test_build_ops_cell_registers_three_roles() -> None:
    hub, scout, striker, logistics = build_ops_cell()
    assert hub.get("scout-1") is scout
    assert hub.get("striker-1") is striker
    assert hub.get("logistics-1") is logistics
    assert hub.audit == [
        "REGISTER:scout-1",
        "REGISTER:striker-1",
        "REGISTER:logistics-1",
    ]


def test_scout_report_contact_routes_to_striker_via_hub() -> None:
    hub, scout, striker, logistics = build_ops_cell()
    results = scout.report_contact("hostile-grid-B4")
    assert results == ["ENGAGE:hostile-grid-B4"]
    assert striker.inbox == ["ENGAGE:hostile-grid-B4"]
    # Logistics is not on the contact path.
    assert logistics.inbox == []
    assert "CONTACT:scout-1:hostile-grid-B4" in hub.audit


def test_striker_request_support_routes_to_logistics_via_hub() -> None:
    hub, scout, striker, logistics = build_ops_cell()
    supply = striker.request_support("resupply-ammo")
    assert supply == "SUPPLY:resupply-ammo→striker-1"
    assert logistics.inbox == ["SUPPLY:resupply-ammo→striker-1"]
    # Scout is not on the support path.
    assert scout.inbox == []
    assert "SUPPORT:striker-1:resupply-ammo" in hub.audit


def test_colleagues_have_no_peer_references() -> None:
    """
    Name wall / structure: colleagues expose hub only — no scout/striker/
    logistics attributes that would form a mesh.
    """
    _, scout, striker, logistics = build_ops_cell()
    mesh_attrs = ("scout", "striker", "logistics", "peers", "colleagues")
    for agent in (scout, striker, logistics):
        for name in mesh_attrs:
            assert not hasattr(agent, name), f"{agent.agent_id} must not hold {name}"
        assert agent.hub is not None


def test_unbound_colleague_raises() -> None:
    scout = Scout("solo")
    with pytest.raises(RuntimeError, match="not bound"):
        scout.report_contact("x")


def test_report_contact_rejects_empty() -> None:
    _, scout, _, _ = build_ops_cell()
    with pytest.raises(ValueError, match="contact"):
        scout.report_contact("")
    with pytest.raises(ValueError, match="contact"):
        scout.report_contact("   ")


def test_request_support_rejects_empty_kind() -> None:
    _, _, striker, _ = build_ops_cell()
    with pytest.raises(ValueError, match="kind"):
        striker.request_support("")


def test_request_support_without_logistics_raises() -> None:
    hub = OpsHub()
    striker = Striker("striker-solo")
    hub.register(striker)
    with pytest.raises(RuntimeError, match="Logistics"):
        striker.request_support("medevac")


def test_duplicate_register_raises() -> None:
    hub = OpsHub()
    hub.register(Scout("s1"))
    with pytest.raises(ValueError, match="duplicate"):
        hub.register(Scout("s1"))


def test_unknown_from_id_on_hub_api() -> None:
    hub = OpsHub()
    with pytest.raises(KeyError, match="unknown"):
        hub.report_contact("ghost", "c1")
    with pytest.raises(KeyError, match="unknown"):
        hub.request_support("ghost", "ammo")


def test_multiple_strikers_all_engage() -> None:
    hub = OpsHub()
    scout = Scout("scout-1")
    s1 = Striker("striker-a")
    s2 = Striker("striker-b")
    hub.register(scout)
    hub.register(s1)
    hub.register(s2)
    lines = scout.report_contact("contact-z")
    assert lines == ["ENGAGE:contact-z", "ENGAGE:contact-z"]
    assert s1.inbox == ["ENGAGE:contact-z"]
    assert s2.inbox == ["ENGAGE:contact-z"]


def test_agent_id_must_be_non_empty() -> None:
    with pytest.raises(ValueError, match="agent_id"):
        Scout("")
    with pytest.raises(ValueError, match="agent_id"):
        Striker("  ")


def test_main_prints_mediator_path(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Mediator" in out or "mediator" in out
    assert "Name wall" in out
    assert "Observer" in out
    assert "report_contact" in out
    assert "request_support" in out
    assert "OK: mediator demo" in out
    assert "no peer mesh" in out or "OpsHub" in out


def test_colleague_is_agent_base() -> None:
    assert issubclass(Scout, AgentColleague)
    assert issubclass(Striker, AgentColleague)
    assert issubclass(Logistics, AgentColleague)
