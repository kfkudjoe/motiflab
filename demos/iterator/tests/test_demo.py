"""Tests for Iterator demo — AgentRoster external traversal."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    AgentRoster,
    AgentRosterIterator,
    AgentView,
    build_sample_roster,
    collect_views,
    main,
)


def test_enroll_and_size() -> None:
    roster = AgentRoster().enroll("R1", "scout", "Alpha")
    assert roster.size() == 1
    roster.enroll("R2", "rifle", "Alpha")
    assert roster.size() == 2


def test_enroll_rejects_empty_fields() -> None:
    roster = AgentRoster()
    with pytest.raises(ValueError, match="callsign"):
        roster.enroll("", "scout", "Alpha")
    with pytest.raises(ValueError, match="role"):
        roster.enroll("R1", "  ", "Alpha")
    with pytest.raises(ValueError, match="squad"):
        roster.enroll("R1", "scout", "")


def test_enroll_returns_self_for_chaining() -> None:
    roster = AgentRoster()
    assert roster.enroll("R1", "scout", "Alpha") is roster


def test_empty_roster_iterator() -> None:
    roster = AgentRoster()
    it = roster.create_iterator()
    assert isinstance(it, AgentRosterIterator)
    assert it.has_next() is False
    assert it.remaining() == 0
    with pytest.raises(StopIteration):
        it.next()


def test_has_next_next_yields_agent_views() -> None:
    roster = (
        AgentRoster()
        .enroll("A1", "scout", "Alpha")
        .enroll("B1", "medic", "Bravo")
    )
    it = roster.create_iterator()
    assert it.has_next() is True
    first = it.next()
    assert isinstance(first, AgentView)
    assert first.callsign == "A1"
    assert first.role == "scout"
    assert first.squad == "Alpha"
    assert first.label() == "A1[scout]@Alpha"
    second = it.next()
    assert second.callsign == "B1"
    assert it.has_next() is False
    with pytest.raises(StopIteration):
        it.next()


def test_traversal_order_squads_sorted_then_enroll() -> None:
    """Alpha before Bravo before Overwatch; within squad, enrollment order."""
    roster = build_sample_roster()
    views = collect_views(roster)
    labels = [v.label() for v in views]
    assert labels == [
        "A1[scout]@Alpha",
        "A2[rifle]@Alpha",
        "B1[medic]@Bravo",
        "O1[sniper]@Overwatch",
    ]


def test_python_iter_protocol() -> None:
    roster = build_sample_roster()
    from_for = [v.callsign for v in roster]
    assert from_for == ["A1", "A2", "B1", "O1"]


def test_create_iterator_and_iter_are_independent() -> None:
    roster = build_sample_roster()
    it1 = roster.create_iterator()
    it2 = roster.create_iterator()
    assert it1.next().callsign == "A1"
    assert it2.next().callsign == "A1"
    assert it1.next().callsign == "A2"
    # it2 still at second position independently
    assert it2.next().callsign == "A2"


def test_internal_map_not_public_api() -> None:
    """Name wall: clients must not get the squad→agents dict as public API."""
    roster = build_sample_roster()
    # No public agents list / by_squad property for free iteration of storage.
    assert not hasattr(type(roster), "by_squad")
    assert not hasattr(type(roster), "agents")
    # Private attribute exists for implementation but is underscore-prefixed.
    assert hasattr(roster, "_by_squad")
    assert isinstance(roster._by_squad, dict)
    # Public surface for structure is names + iterator, not the map.
    assert roster.squad_names() == ("Alpha", "Bravo", "Overwatch")
    assert all(isinstance(v, AgentView) for v in roster)


def test_agent_view_is_frozen() -> None:
    v = AgentView(callsign="X", role="ops", squad="Zulu")
    with pytest.raises(Exception):
        v.callsign = "Y"  # type: ignore[misc]


def test_collect_views_matches_size() -> None:
    roster = build_sample_roster()
    views = collect_views(roster)
    assert len(views) == roster.size() == 4


def test_main_prints_name_wall_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Name wall: Iterator" in out
    assert "has_next" in out
    assert "A1[scout]@Alpha" in out
    assert "OK: iterator demo" in out
    assert "_by_squad" in out  # client never saw it (message)
