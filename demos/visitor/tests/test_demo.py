"""pytest for visitor demo — double-dispatch open ops over mission tasks."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/visitor/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    CostVisitor,
    GroupTask,
    LeafTask,
    StatusReportVisitor,
    TaskElement,
    TaskVisitor,
    build_sample_mission,
    main,
    run_cost,
    run_status_report,
)


# --- Leaf / Group construction -----------------------------------------------


def test_leaf_task_fields() -> None:
    leaf = LeafTask("Scout ridge", 3, "done")
    assert leaf.name == "Scout ridge"
    assert leaf.cost == 3
    assert leaf.status == "done"


def test_leaf_rejects_invalid() -> None:
    with pytest.raises(ValueError, match="name"):
        LeafTask("", 1)
    with pytest.raises(ValueError, match="cost"):
        LeafTask("x", -1)
    with pytest.raises(ValueError, match="status"):
        LeafTask("x", 1, "  ")


def test_group_add_chain_and_children() -> None:
    g = GroupTask("Recon")
    a = LeafTask("A", 1)
    b = LeafTask("B", 2)
    assert g.add(a) is g
    g.add(b)
    assert g.children() == (a, b)


def test_group_rejects_self_and_empty_name() -> None:
    g = GroupTask("G")
    with pytest.raises(ValueError, match="itself"):
        g.add(g)
    with pytest.raises(ValueError, match="name"):
        GroupTask("  ")


# --- Double dispatch ---------------------------------------------------------


def test_leaf_accept_dispatches_visit_leaf() -> None:
    seen: list[str] = []

    class Probe:
        def visit_leaf(self, task: LeafTask) -> None:
            seen.append(f"leaf:{task.name}")

        def visit_group(self, task: GroupTask) -> None:
            seen.append(f"group:{task.name}")

    LeafTask("Solo", 1).accept(Probe())
    assert seen == ["leaf:Solo"]


def test_group_accept_dispatches_visit_group_only() -> None:
    """Group accept double-dispatches; does not auto-walk children."""
    seen: list[str] = []

    class Probe:
        def visit_leaf(self, task: LeafTask) -> None:
            seen.append(f"leaf:{task.name}")

        def visit_group(self, task: GroupTask) -> None:
            seen.append(f"group:{task.name}")

    GroupTask("Root").add(LeafTask("Child", 1)).accept(Probe())
    assert seen == ["group:Root"]


def test_cost_visitor_recurses_via_accept() -> None:
    root = (
        GroupTask("Root")
        .add(LeafTask("A", 3, "done"))
        .add(GroupTask("Sub").add(LeafTask("B", 7, "ready")))
    )
    v = CostVisitor()
    root.accept(v)
    assert v.total == 10
    assert v.leaf_count == 2


def test_status_report_visitor_indents() -> None:
    root = (
        GroupTask("Root")
        .add(LeafTask("A", 1, "pending"))
        .add(GroupTask("Sub").add(LeafTask("B", 2, "done")))
    )
    v = StatusReportVisitor()
    root.accept(v)
    assert v.lines[0] == "+ Root (group, 2 direct)"
    assert v.lines[1] == "  - A [pending] cost=1"
    assert v.lines[2] == "  + Sub (group, 1 direct)"
    assert v.lines[3] == "    - B [done] cost=2"


# --- Sample mission + helpers ------------------------------------------------


def test_sample_mission_cost_total() -> None:
    # Scout 3 + Map 2 + Prep 5 + Overwatch 4 = 14
    v = run_cost(build_sample_mission())
    assert v.total == 14
    assert v.leaf_count == 4


def test_sample_status_report_covers_tree() -> None:
    v = run_status_report(build_sample_mission())
    joined = "\n".join(v.lines)
    assert "Op-Nightfall" in joined
    assert "Recon" in joined
    assert "Strike" in joined
    assert "Scout ridge" in joined
    assert "Overwatch" in joined
    assert "Nested support" in joined


def test_protocols_satisfied() -> None:
    leaf: TaskElement = LeafTask("L", 1)
    group: TaskElement = GroupTask("G").add(leaf)
    assert isinstance(leaf, TaskElement)
    assert isinstance(group, TaskElement)
    assert isinstance(CostVisitor(), TaskVisitor)
    assert isinstance(StatusReportVisitor(), TaskVisitor)


def test_open_ops_same_structure_two_visitors() -> None:
    """Two ops on one tree — elements unchanged between runs."""
    mission = build_sample_mission()
    c1 = run_cost(mission)
    r1 = run_status_report(mission)
    c2 = run_cost(mission)
    assert c1.total == c2.total == 14
    assert len(r1.lines) >= 5


def test_main_prints_name_wall_and_both_ops(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main()
    out = capsys.readouterr().out
    assert "Name wall: Visitor open ops over stable structure" in out
    assert "CostVisitor" in out
    assert "StatusReportVisitor" in out
    assert "total cost:" in out
    assert "Op-Nightfall" in out
    assert "OK: visitor demo" in out
