"""
State — multi-agent unit lifecycle as a constrained mode machine.

Name wall: State ≠ Strategy.
  - State: behavior is bound to *lifecycle mode*. The context (AgentUnit)
    holds one current state object; events trigger *allowed* transitions on
    a fixed graph (Idle → EnRoute → Engaged → RTB → Idle). Illegal moves
    raise. Mode change *is* the point — what the unit may do next depends
    on where it is in the mission lifecycle.
  - Strategy: interchangeable algorithms for the *same* step, chosen by the
    client or context without a transition graph. Swapping strategies does
    not encode "you may only contact while EnRoute." Free algorithm swap,
    not lifecycle mode.

Structure (GoF-style):
  Context        → AgentUnit (unit_id; delegates events; holds current state)
  State          → UnitState (start_mission · contact · withdraw)
  ConcreteStates → Idle, EnRoute, Engaged, RTB

Transition graph (events only: start_mission / contact / withdraw):
  Idle     + start_mission → EnRoute
  EnRoute  + contact       → Engaged
  EnRoute  + withdraw      → RTB      (abort before contact)
  Engaged  + withdraw      → RTB
  RTB      + withdraw      → Idle     (secure / stand down at base)
  All other event×state pairs raise IllegalTransition.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Type


# --- Exception ---------------------------------------------------------------


class IllegalTransition(RuntimeError):
    """Raised when an event is not allowed in the unit's current lifecycle mode."""


# --- State interface ---------------------------------------------------------


class UnitState(ABC):
    """
    State: lifecycle mode for an AgentUnit.

    Concrete states own which events are legal and which mode follows.
    Behavior is mode-tied — not a free Strategy swap for one operation.
    """

    name: str

    @abstractmethod
    def start_mission(self, unit: AgentUnit) -> None:
        """Deploy / leave base toward objective."""

    @abstractmethod
    def contact(self, unit: AgentUnit) -> None:
        """Target or threat contact — enter engagement."""

    @abstractmethod
    def withdraw(self, unit: AgentUnit) -> None:
        """Break off or complete RTB stand-down."""


def _reject(unit: AgentUnit, event: str) -> None:
    raise IllegalTransition(
        f"illegal: {event!r} while state={unit.state_name!r} (unit={unit.unit_id!r})"
    )


# --- Concrete states ---------------------------------------------------------


class Idle(UnitState):
    """At base / ready — only start_mission is legal."""

    name = "Idle"

    def start_mission(self, unit: AgentUnit) -> None:
        unit._transition_to(EnRoute)

    def contact(self, unit: AgentUnit) -> None:
        _reject(unit, "contact")

    def withdraw(self, unit: AgentUnit) -> None:
        _reject(unit, "withdraw")


class EnRoute(UnitState):
    """Transit to objective — contact engages; withdraw aborts to RTB."""

    name = "EnRoute"

    def start_mission(self, unit: AgentUnit) -> None:
        _reject(unit, "start_mission")

    def contact(self, unit: AgentUnit) -> None:
        unit._transition_to(Engaged)

    def withdraw(self, unit: AgentUnit) -> None:
        unit._transition_to(RTB)


class Engaged(UnitState):
    """In contact — only withdraw (break contact → RTB) is legal."""

    name = "Engaged"

    def start_mission(self, unit: AgentUnit) -> None:
        _reject(unit, "start_mission")

    def contact(self, unit: AgentUnit) -> None:
        _reject(unit, "contact")

    def withdraw(self, unit: AgentUnit) -> None:
        unit._transition_to(RTB)


class RTB(UnitState):
    """Return to base — withdraw completes stand-down → Idle."""

    name = "RTB"

    def start_mission(self, unit: AgentUnit) -> None:
        _reject(unit, "start_mission")

    def contact(self, unit: AgentUnit) -> None:
        _reject(unit, "contact")

    def withdraw(self, unit: AgentUnit) -> None:
        unit._transition_to(Idle)


# --- Context -----------------------------------------------------------------


class AgentUnit:
    """
    Context: one agent unit whose operations are delegated to the current
    lifecycle state. Clients call events on the unit; states perform the
    constrained transitions.
    """

    def __init__(self, unit_id: str) -> None:
        if not unit_id or not unit_id.strip():
            raise ValueError("unit_id must be non-empty")
        self.unit_id = unit_id.strip()
        self._state: UnitState = Idle()
        self.history: List[str] = [self._state.name]

    @property
    def state(self) -> UnitState:
        return self._state

    @property
    def state_name(self) -> str:
        return self._state.name

    def _transition_to(self, state_cls: Type[UnitState]) -> None:
        self._state = state_cls()
        self.history.append(self._state.name)

    def start_mission(self) -> None:
        self._state.start_mission(self)

    def contact(self) -> None:
        self._state.contact(self)

    def withdraw(self) -> None:
        self._state.withdraw(self)


# --- Demo paths --------------------------------------------------------------


def run_happy_path(unit_id: str = "alpha-1") -> AgentUnit:
    """
    Full legal cycle: Idle → EnRoute → Engaged → RTB → Idle.
    """
    unit = AgentUnit(unit_id)
    unit.start_mission()
    unit.contact()
    unit.withdraw()
    unit.withdraw()  # RTB stand-down
    return unit


def run_abort_path(unit_id: str = "bravo-2") -> AgentUnit:
    """
    Abort before contact: Idle → EnRoute → RTB → Idle.
    """
    unit = AgentUnit(unit_id)
    unit.start_mission()
    unit.withdraw()  # EnRoute abort
    unit.withdraw()  # RTB stand-down
    return unit


def main() -> None:
    print("State demo · AgentUnit lifecycle")
    print("Name wall: State ≠ Strategy (lifecycle mode vs free algorithm swap)")
    print()

    print("=== 1) Happy path: Idle → EnRoute → Engaged → RTB → Idle ===")
    happy = run_happy_path()
    print(f"  unit:    {happy.unit_id}")
    print(f"  history: {' → '.join(happy.history)}")
    print(f"  final:   {happy.state_name}")

    print()
    print("=== 2) Abort path: Idle → EnRoute → RTB → Idle ===")
    abort = run_abort_path()
    print(f"  unit:    {abort.unit_id}")
    print(f"  history: {' → '.join(abort.history)}")
    print(f"  final:   {abort.state_name}")

    print()
    print("=== 3) Illegal transition raises ===")
    bad = AgentUnit("charlie-3")
    try:
        bad.contact()  # Idle cannot contact
        print("  ERROR: expected IllegalTransition")
    except IllegalTransition as exc:
        print(f"  raised: {exc}")

    print()
    print("OK: state demo (lifecycle modes · illegal transitions raise)")


if __name__ == "__main__":
    main()
