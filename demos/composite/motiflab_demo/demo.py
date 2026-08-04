"""
Composite — multi-agent C2 force structure (part–whole tree).

Name wall: Composite part–whole uniform ops.
  - Composite: clients call the same Component protocol on leaves and groups
    (status / headcount). Nested UnitGroups recurse; the client never branches
    on “is this a leaf?” to roll up the force tree.
  - Ad-hoc tree walk: type checks, separate leaf vs group APIs, or client-side
    recursion that knows the hierarchy shape. Breaks when a new component kind
    appears; ops are not uniform across the part–whole hierarchy.

Structure (GoF-style):
  Component  → protocol status() -> str · headcount() -> int
  Leaf       → AgentLeaf (single operator; headcount == 1)
  Composite  → UnitGroup (children: Component…; recursive status/headcount)
  Client     → walk_statuses / main — treat root as Component only
"""

from __future__ import annotations

from typing import List, Protocol, runtime_checkable


# --- Component protocol ------------------------------------------------------


@runtime_checkable
class Component(Protocol):
    """Uniform part–whole surface: leaf and composite answer the same ops."""

    def status(self) -> str:
        """Human-readable readiness / rollup for this node."""
        ...

    def headcount(self) -> int:
        """Personnel under this node (1 for a leaf; sum of children for a group)."""
        ...


# --- Leaf --------------------------------------------------------------------


class AgentLeaf:
    """
    Leaf in the force tree: one operator with a callsign and role.

    Implements Component; no children. headcount is always 1.
    """

    def __init__(self, callsign: str, role: str) -> None:
        if not callsign or not callsign.strip():
            raise ValueError("callsign must be non-empty")
        if not role or not role.strip():
            raise ValueError("role must be non-empty")
        self.callsign = callsign.strip()
        self.role = role.strip()

    def status(self) -> str:
        return f"{self.callsign}[{self.role}] ready"

    def headcount(self) -> int:
        return 1


# --- Composite ---------------------------------------------------------------


class UnitGroup:
    """
    Composite: a named unit that holds zero or more Component children.

    Children may be AgentLeaf or nested UnitGroup. status and headcount
    recurse over children so clients use the same ops as on a leaf.
    """

    def __init__(self, designation: str) -> None:
        if not designation or not designation.strip():
            raise ValueError("designation must be non-empty")
        self.designation = designation.strip()
        self._children: List[Component] = []

    def add(self, child: Component) -> UnitGroup:
        """Attach a leaf or nested group; returns self for chaining."""
        if child is self:
            raise ValueError("UnitGroup cannot contain itself")
        self._children.append(child)
        return self

    def remove(self, child: Component) -> None:
        self._children.remove(child)

    def children(self) -> tuple[Component, ...]:
        return tuple(self._children)

    def status(self) -> str:
        """Rollup: designation + child statuses (recursive for nested groups)."""
        if not self._children:
            return f"{self.designation} {{empty}}"
        parts = "; ".join(c.status() for c in self._children)
        return f"{self.designation} {{{parts}}}"

    def headcount(self) -> int:
        """Sum of headcounts over all descendants (leaves contribute 1 each)."""
        return sum(c.headcount() for c in self._children)


# --- Uniform client walk -----------------------------------------------------


def walk_statuses(root: Component) -> list[str]:
    """
    Client walk that only uses Component ops — no isinstance on leaf/group.

    Returns a flat list of status strings by descending into UnitGroup children
    when present, still treating every node as Component for status/headcount.
    """
    lines: list[str] = [f"{root.status()} | n={root.headcount()}"]
    # Optional structural descent: only UnitGroup exposes children(); leaves do not.
    # Callers that need a pure opaque walk stop at status/headcount alone.
    kids = getattr(root, "children", None)
    if callable(kids):
        for child in kids():
            lines.extend(walk_statuses(child))
    return lines


def build_sample_force() -> UnitGroup:
    """
    Sample C2 tree:

        TF-North
        ├── Alpha Squad
        │   ├── R1[scout]
        │   └── R2[rifle]
        └── Bravo Squad
            ├── R3[medic]
            └── Overwatch
                └── R4[sniper]
    """
    alpha = (
        UnitGroup("Alpha Squad")
        .add(AgentLeaf("R1", "scout"))
        .add(AgentLeaf("R2", "rifle"))
    )
    overwatch = UnitGroup("Overwatch").add(AgentLeaf("R4", "sniper"))
    bravo = (
        UnitGroup("Bravo Squad")
        .add(AgentLeaf("R3", "medic"))
        .add(overwatch)
    )
    return UnitGroup("TF-North").add(alpha).add(bravo)


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Print uniform Component ops over the sample force tree."""
    print("Composite demo · multi-agent C2 force structure")
    print("Name wall: Composite part–whole uniform ops")
    print()

    force: Component = build_sample_force()
    # Client holds only Component — same status/headcount whether leaf or group.
    print(f"root status:    {force.status()}")
    print(f"root headcount: {force.headcount()}")
    print()
    print("uniform walk:")
    for line in walk_statuses(force):
        print(f"  {line}")
    print()
    print("OK: composite demo (part–whole uniform ops)")


if __name__ == "__main__":
    main()
