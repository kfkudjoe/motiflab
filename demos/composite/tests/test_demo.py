"""Tests for Composite demo — C2 force tree part–whole uniform ops."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import (
    AgentLeaf,
    Component,
    UnitGroup,
    build_sample_force,
    main,
    walk_statuses,
)


def test_agent_leaf_status_and_headcount() -> None:
    leaf = AgentLeaf("R1", "scout")
    assert leaf.status() == "R1[scout] ready"
    assert leaf.headcount() == 1


def test_leaf_rejects_empty_fields() -> None:
    with pytest.raises(ValueError, match="callsign"):
        AgentLeaf("", "scout")
    with pytest.raises(ValueError, match="role"):
        AgentLeaf("R1", "  ")


def test_unit_group_empty() -> None:
    g = UnitGroup("Empty Det")
    assert g.headcount() == 0
    assert "empty" in g.status().lower()
    assert g.children() == ()


def test_unit_group_recursive_headcount_and_status() -> None:
    squad = (
        UnitGroup("Alpha")
        .add(AgentLeaf("A1", "rifle"))
        .add(AgentLeaf("A2", "medic"))
    )
    assert squad.headcount() == 2
    st = squad.status()
    assert "Alpha" in st
    assert "A1[rifle]" in st
    assert "A2[medic]" in st


def test_nested_groups_rollup() -> None:
    force = build_sample_force()
    # R1, R2, R3, R4
    assert force.headcount() == 4
    assert isinstance(force, UnitGroup)
    assert force.designation == "TF-North"
    st = force.status()
    assert "TF-North" in st
    assert "Alpha Squad" in st
    assert "Bravo Squad" in st
    assert "Overwatch" in st
    assert "R4[sniper]" in st


def test_add_returns_self_for_chaining() -> None:
    g = UnitGroup("G")
    leaf = AgentLeaf("X", "ops")
    assert g.add(leaf) is g


def test_remove_child() -> None:
    g = UnitGroup("G")
    a = AgentLeaf("A", "rifle")
    b = AgentLeaf("B", "scout")
    g.add(a).add(b)
    g.remove(a)
    assert g.headcount() == 1
    assert g.children() == (b,)


def test_self_add_rejected() -> None:
    g = UnitGroup("G")
    with pytest.raises(ValueError, match="itself"):
        g.add(g)


def test_component_protocol_satisfied() -> None:
    leaf: Component = AgentLeaf("L", "role")
    group: Component = UnitGroup("U").add(leaf)
    assert leaf.headcount() == 1
    assert group.headcount() == 1
    assert isinstance(leaf, Component)
    assert isinstance(group, Component)


def test_uniform_client_no_type_branch_for_ops() -> None:
    """Client rolls up via Component only — same calls on leaf and group."""
    nodes: list[Component] = [
        AgentLeaf("Solo", "relay"),
        UnitGroup("Pair")
        .add(AgentLeaf("P1", "a"))
        .add(AgentLeaf("P2", "b")),
    ]
    counts = [n.headcount() for n in nodes]
    statuses = [n.status() for n in nodes]
    assert counts == [1, 2]
    assert "Solo[relay]" in statuses[0]
    assert "Pair" in statuses[1]


def test_walk_statuses_covers_tree() -> None:
    force = build_sample_force()
    lines = walk_statuses(force)
    assert len(lines) >= 5  # root + nested groups + leaves appear
    joined = "\n".join(lines)
    assert "TF-North" in joined
    assert "n=4" in joined
    assert "R1[scout]" in joined
    assert "R4[sniper]" in joined


def test_main_prints_uniform_walk(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Name wall: Composite part" in out
    assert "root headcount:" in out
    assert "uniform walk:" in out
    assert "OK: composite demo" in out
