"""
Visitor — mission structure ops (open operations over a stable task tree).

Name wall: Visitor open ops over stable structure.
  - Visitor: new operations live in visitor classes (CostVisitor, StatusReportVisitor).
    Element types (LeafTask, GroupTask) stay fixed; each only exposes accept(visitor)
    and double-dispatches to visit_leaf / visit_group. Add a report or rollup without
    editing the task hierarchy.
  - Element-bound ops: every new concern becomes methods on LeafTask/GroupTask (or
    client-side isinstance walks). Hierarchy reopens for each operation; ops are not
    open over a stable structure.

Structure (GoF-style):
  Element   → TaskElement protocol · accept(visitor)
  Leaf      → LeafTask (name, cost, status)
  Composite → GroupTask (children; accept only dispatches visit_group)
  Visitor   → TaskVisitor protocol · visit_leaf / visit_group
  Concrete  → CostVisitor · StatusReportVisitor (each owns traversal in visit_group)
  Client    → build_sample_mission / main — run visitors without type switches
"""

from __future__ import annotations

from typing import List, Protocol, runtime_checkable


# --- Forward-friendly visitor protocol ---------------------------------------


@runtime_checkable
class TaskVisitor(Protocol):
    """Open operations: one visit_* per concrete element type (double dispatch)."""

    def visit_leaf(self, task: LeafTask) -> None:
        ...

    def visit_group(self, task: GroupTask) -> None:
        ...


# --- Element protocol --------------------------------------------------------


@runtime_checkable
class TaskElement(Protocol):
    """Stable structure surface: elements only accept visitors."""

    def accept(self, visitor: TaskVisitor) -> None:
        """Double-dispatch: self type + visitor type → visit_*."""
        ...


# --- Concrete elements (stable structure) ------------------------------------


class LeafTask:
    """
    Leaf mission task: name, effort cost, readiness status.

    accept → visitor.visit_leaf(self). No knowledge of cost rollup or reporting.
    """

    def __init__(self, name: str, cost: int, status: str = "pending") -> None:
        if not name or not name.strip():
            raise ValueError("name must be non-empty")
        if cost < 0:
            raise ValueError("cost must be non-negative")
        if not status or not status.strip():
            raise ValueError("status must be non-empty")
        self.name = name.strip()
        self.cost = cost
        self.status = status.strip()

    def accept(self, visitor: TaskVisitor) -> None:
        visitor.visit_leaf(self)


class GroupTask:
    """
    Composite mission node: named group of TaskElement children.

    accept only double-dispatches to visit_group. Traversal of children is an
    open concern owned by each visitor (visit_group recurses via child.accept).
    """

    def __init__(self, name: str) -> None:
        if not name or not name.strip():
            raise ValueError("name must be non-empty")
        self.name = name.strip()
        self._children: List[TaskElement] = []

    def add(self, child: TaskElement) -> GroupTask:
        """Attach leaf or nested group; returns self for chaining."""
        if child is self:
            raise ValueError("GroupTask cannot contain itself")
        self._children.append(child)
        return self

    def children(self) -> tuple[TaskElement, ...]:
        return tuple(self._children)

    def accept(self, visitor: TaskVisitor) -> None:
        visitor.visit_group(self)


# --- Concrete visitors (open ops) --------------------------------------------


class CostVisitor:
    """
    Operation 1: total effort cost over the mission tree.

    Added without changing LeafTask / GroupTask — only visit_* implementations.
    """

    def __init__(self) -> None:
        self.total: int = 0
        self.leaf_count: int = 0

    def visit_leaf(self, task: LeafTask) -> None:
        self.total += task.cost
        self.leaf_count += 1

    def visit_group(self, task: GroupTask) -> None:
        for child in task.children():
            child.accept(self)


class StatusReportVisitor:
    """
    Operation 2: indented status lines for every node.

    Second open op on the same stable structure — no new methods on elements.
    """

    def __init__(self) -> None:
        self.lines: List[str] = []
        self._depth: int = 0

    def visit_leaf(self, task: LeafTask) -> None:
        pad = "  " * self._depth
        self.lines.append(f"{pad}- {task.name} [{task.status}] cost={task.cost}")

    def visit_group(self, task: GroupTask) -> None:
        pad = "  " * self._depth
        n = len(task.children())
        self.lines.append(f"{pad}+ {task.name} (group, {n} direct)")
        self._depth += 1
        for child in task.children():
            child.accept(self)
        self._depth -= 1


# --- Sample mission + CLI ----------------------------------------------------


def build_sample_mission() -> GroupTask:
    """
    Sample mission tree:

        Op-Nightfall
        ├── Recon
        │   ├── Scout ridge (cost 3, done)
        │   └── Map routes (cost 2, pending)
        └── Strike
            ├── Prep charges (cost 5, ready)
            └── Nested support
                └── Overwatch (cost 4, ready)
    """
    recon = (
        GroupTask("Recon")
        .add(LeafTask("Scout ridge", 3, "done"))
        .add(LeafTask("Map routes", 2, "pending"))
    )
    support = GroupTask("Nested support").add(LeafTask("Overwatch", 4, "ready"))
    strike = (
        GroupTask("Strike")
        .add(LeafTask("Prep charges", 5, "ready"))
        .add(support)
    )
    return GroupTask("Op-Nightfall").add(recon).add(strike)


def run_cost(root: TaskElement) -> CostVisitor:
    """Apply CostVisitor; returns visitor with total and leaf_count."""
    visitor = CostVisitor()
    root.accept(visitor)
    return visitor


def run_status_report(root: TaskElement) -> StatusReportVisitor:
    """Apply StatusReportVisitor; returns visitor with lines."""
    visitor = StatusReportVisitor()
    root.accept(visitor)
    return visitor


def main() -> None:
    """Print two open ops over the same stable mission structure."""
    print("Visitor demo · mission structure ops")
    print("Name wall: Visitor open ops over stable structure")
    print()

    mission = build_sample_mission()

    print("=== 1) CostVisitor (rollup without editing elements) ===")
    cost_v = run_cost(mission)
    print(f"  total cost:  {cost_v.total}")
    print(f"  leaf tasks:  {cost_v.leaf_count}")
    print("  → cost op lives in the visitor, not on LeafTask/GroupTask")

    print()
    print("=== 2) StatusReportVisitor (second op, same tree) ===")
    report_v = run_status_report(mission)
    for line in report_v.lines:
        print(f"  {line}")
    print("  → report op added without changing the element hierarchy")
    print()
    print("OK: visitor demo (open ops over stable structure)")


if __name__ == "__main__":
    main()
