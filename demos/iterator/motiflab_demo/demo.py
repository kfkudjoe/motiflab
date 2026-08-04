"""
Iterator — multi-agent AgentRoster aggregate with encapsulated traversal.

Name wall: Iterator ≠ just using Python `for`
  - Iterator (pattern): the aggregate (AgentRoster) owns a private structure
    (dict-by-squad). An external iterator object holds traversal state and
    yields AgentView without ever exposing the internal map to clients.
    Clients depend on has_next/next (or __iter__/__next__), not on dict keys,
    list indexes, or nested loops over squad buckets.
  - Just using `for`: iterating a public list/dict the client already holds.
    That is language sugar over a known collection — not encapsulating how
    the aggregate is stored or walked. If storage changes (dict → tree),
    every client loop breaks; with Iterator, only create_iterator changes.

Structure (GoF-style):
  Aggregate   → AgentRoster (private _by_squad: dict[str, list[_Agent]])
  Iterator    → AgentRosterIterator (has_next / next; also __iter__/__next__)
  Element     → AgentView (read-only projection; no map leak)
  Client      → main() / tests — create_iterator or for-view over roster
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


# --- Element (public projection) ---------------------------------------------


@dataclass(frozen=True)
class AgentView:
    """
    Read-only view of one enrolled agent.

    Yielded by the iterator so clients never touch internal _Agent records
    or the squad map.
    """

    callsign: str
    role: str
    squad: str

    def label(self) -> str:
        return f"{self.callsign}[{self.role}]@{self.squad}"


# --- Internal record (not part of the public API surface) --------------------


@dataclass
class _Agent:
    """Private roster entry; clients only see AgentView via the iterator."""

    callsign: str
    role: str
    squad: str

    def as_view(self) -> AgentView:
        return AgentView(
            callsign=self.callsign,
            role=self.role,
            squad=self.squad,
        )


# --- Aggregate ---------------------------------------------------------------


class AgentRoster:
    """
    Aggregate: multi-agent roster stored by squad in a private dict.

    Clients enroll agents and obtain an external iterator. The map itself
    is never returned or iterated by callers.
    """

    def __init__(self) -> None:
        # Internal structure: squad name → ordered agent records.
        # Name wall: this map must stay private; traversal goes through
        # AgentRosterIterator only.
        self._by_squad: Dict[str, List[_Agent]] = {}
        self._count = 0

    def enroll(self, callsign: str, role: str, squad: str) -> AgentRoster:
        """Register an agent under a squad bucket; returns self for chaining."""
        if not callsign or not callsign.strip():
            raise ValueError("callsign must be non-empty")
        if not role or not role.strip():
            raise ValueError("role must be non-empty")
        if not squad or not squad.strip():
            raise ValueError("squad must be non-empty")
        callsign = callsign.strip()
        role = role.strip()
        squad = squad.strip()
        bucket = self._by_squad.setdefault(squad, [])
        bucket.append(_Agent(callsign=callsign, role=role, squad=squad))
        self._count += 1
        return self

    def size(self) -> int:
        """Number of enrolled agents (no structure leak)."""
        return self._count

    def squad_names(self) -> tuple[str, ...]:
        """
        Stable, sorted squad labels only — not the agent map.

        Useful for demos/tests that need metadata without exposing storage.
        """
        return tuple(sorted(self._by_squad.keys()))

    def create_iterator(self) -> AgentRosterIterator:
        """
        External iterator factory: snapshot traversal state off the roster.

        Snapshot order: squads sorted by name, agents in enrollment order
        within each squad. Clients never walk _by_squad themselves.
        """
        return AgentRosterIterator(self._snapshot_views())

    def __iter__(self) -> AgentRosterIterator:
        """Pythonic sugar over create_iterator — still the Iterator pattern."""
        return self.create_iterator()

    def _snapshot_views(self) -> List[AgentView]:
        """Flatten private map into ordered AgentView list for one pass."""
        views: List[AgentView] = []
        for squad in sorted(self._by_squad.keys()):
            for agent in self._by_squad[squad]:
                views.append(agent.as_view())
        return views


# --- Iterator ----------------------------------------------------------------


class AgentRosterIterator:
    """
    External iterator over AgentView.

    Encapsulates position (cursor) and the traversal sequence. Clients use
    has_next/next or the Python iterator protocol; they never see the
    aggregate's dict-by-squad layout.
    """

    def __init__(self, views: List[AgentView]) -> None:
        self._views = views
        self._index = 0

    def has_next(self) -> bool:
        """True while more AgentViews remain in this traversal."""
        return self._index < len(self._views)

    def next(self) -> AgentView:
        """
        Advance and return the next AgentView.

        Raises StopIteration when exhausted (same signal as __next__).
        """
        if not self.has_next():
            raise StopIteration("AgentRosterIterator exhausted")
        view = self._views[self._index]
        self._index += 1
        return view

    def __iter__(self) -> AgentRosterIterator:
        return self

    def __next__(self) -> AgentView:
        return self.next()

    def remaining(self) -> int:
        """How many elements are left (for tests; no aggregate leak)."""
        return max(0, len(self._views) - self._index)


# --- Sample data -------------------------------------------------------------


def build_sample_roster() -> AgentRoster:
    """
    Sample multi-squad roster:

        Alpha  → A1 scout, A2 rifle
        Bravo  → B1 medic
        Overwatch → O1 sniper
    """
    return (
        AgentRoster()
        .enroll("A1", "scout", "Alpha")
        .enroll("A2", "rifle", "Alpha")
        .enroll("B1", "medic", "Bravo")
        .enroll("O1", "sniper", "Overwatch")
    )


def collect_views(roster: AgentRoster) -> List[AgentView]:
    """Client helper: drain external iterator into a list of AgentViews."""
    out: List[AgentView] = []
    it = roster.create_iterator()
    while it.has_next():
        out.append(it.next())
    return out


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Client path: enroll → create_iterator / for-loop over AgentView only."""
    print("Iterator demo · multi-agent AgentRoster aggregate")
    print("Name wall: Iterator ≠ just using Python for (encapsulated traversal)")
    print()

    roster = build_sample_roster()
    print(f"roster size:  {roster.size()}")
    print(f"squad names:  {', '.join(roster.squad_names())}")
    print()

    print("external iterator (has_next / next):")
    it = roster.create_iterator()
    while it.has_next():
        view = it.next()
        print(f"  {view.label()}")
    print()

    print("python protocol (__iter__ / __next__) — still Iterator pattern:")
    for view in roster:
        print(f"  {view.label()}")
    print()

    print("Client never saw _by_squad; only AgentView via the iterator.")
    print()
    print("OK: iterator demo (encapsulated roster traversal)")


if __name__ == "__main__":
    main()
