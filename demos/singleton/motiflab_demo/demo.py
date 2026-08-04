"""
Orchestrator event bus — classic Singleton vs inject-at-composition-root.

WHEN singleton fits
  Process-wide uniqueness is the force: one shared bus for all agents in the
  process so publish/subscribe traffic is process-global by design.

WHEN-NOT (preferred alternative under test / multi-tenant isolation)
  Do not reach for ProcessEventBus.get_instance(). Inject an EventBus protocol
  at the composition root (ExplicitBus). Two agents wired to separate bus
  instances must NOT share traffic — isolation is a construction property,
  not a runtime toggle on a global singleton.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Shared protocol — both paths implement the same surface
# ---------------------------------------------------------------------------


@runtime_checkable
class EventBus(Protocol):
    """Minimal publish/subscribe surface used by agents."""

    def subscribe(self, topic: str, handler: Callable[[str], None]) -> None: ...

    def publish(self, topic: str, payload: str) -> None: ...


Handler = Callable[[str], None]


# ---------------------------------------------------------------------------
# 1) Classic singleton — controlled unique instance + get_instance
# ---------------------------------------------------------------------------


_SINGLETON_TOKEN = object()


class ProcessEventBus:
    """
    Process-wide event bus singleton.

    Use when: the product *requires* one shared bus for the whole process
    (e.g. a true process orchestrator where global traffic is the feature).

    When-not: unit tests, multi-tenant agents, or any case where isolation
    matters — prefer ExplicitBus injected at the composition root instead of
    calling get_instance() from constructors.
    """

    _instance: ProcessEventBus | None = None

    def __init__(self, _token: object | None = None) -> None:
        # Controlled construction: only get_instance may pass the private token.
        if _token is not _SINGLETON_TOKEN:
            raise RuntimeError(
                "ProcessEventBus is a singleton — use ProcessEventBus.get_instance(). "
                "If you need isolated buses, inject ExplicitBus at the composition root."
            )
        self._subs: Dict[str, List[Handler]] = {}

    @classmethod
    def get_instance(cls) -> ProcessEventBus:
        """Controlled unique instance — process-wide force of uniqueness."""
        if cls._instance is None:
            cls._instance = cls(_token=_SINGLETON_TOKEN)
        return cls._instance

    @classmethod
    def _reset_for_tests(cls) -> None:
        """
        Test-only escape hatch. Presence of this method is itself a smell:
        if tests must reset a global, prefer ExplicitBus injection instead.
        """
        cls._instance = None

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._subs.setdefault(topic, []).append(handler)

    def publish(self, topic: str, payload: str) -> None:
        for handler in self._subs.get(topic, []):
            handler(payload)


# ---------------------------------------------------------------------------
# 2) Explicit bus — plain instance; composition root owns wiring
# ---------------------------------------------------------------------------


class ExplicitBus:
    """
    Non-singleton event bus. Create one (or many) at the composition root.

    Preferred when tests need isolation: each test (or each agent group)
    gets its own ExplicitBus; no process-global state to reset.
    """

    def __init__(self) -> None:
        self._subs: Dict[str, List[Handler]] = {}

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._subs.setdefault(topic, []).append(handler)

    def publish(self, topic: str, payload: str) -> None:
        for handler in self._subs.get(topic, []):
            handler(payload)


# ---------------------------------------------------------------------------
# Agent — depends on EventBus protocol, not on a concrete singleton
# ---------------------------------------------------------------------------


@dataclass
class Agent:
    """
    Orchestrator participant. Bus is injected — never fetched via get_instance
    inside the agent. That keeps when-not (isolation) a wiring decision.
    """

    name: str
    bus: EventBus
    inbox: List[str] = field(default_factory=list)

    def listen(self, topic: str) -> None:
        def _on(payload: str) -> None:
            self.inbox.append(payload)

        self.bus.subscribe(topic, _on)

    def announce(self, topic: str, message: str) -> None:
        self.bus.publish(topic, f"{self.name}:{message}")


# ---------------------------------------------------------------------------
# Demos — main() surfaces both paths
# ---------------------------------------------------------------------------


def run_singleton_path() -> tuple[list[str], list[str]]:
    """
    Classic path: both agents share ProcessEventBus.get_instance().
    Traffic is process-global by force of the singleton.
    """
    ProcessEventBus._reset_for_tests()
    bus = ProcessEventBus.get_instance()
    # Identity check: second get_instance returns the same object.
    assert bus is ProcessEventBus.get_instance()

    alpha = Agent("alpha", bus)
    beta = Agent("beta", bus)
    alpha.listen("task")
    beta.listen("task")
    alpha.announce("task", "singleton-shared")

    # Both hear the event — shared bus is the point of the singleton.
    return list(alpha.inbox), list(beta.inbox)


def run_when_not_path() -> tuple[list[str], list[str], list[str], list[str]]:
    """
    When-not path: composition root injects separate ExplicitBus instances.
    Two agent pairs do NOT share traffic — isolation without touching globals.
    """
    bus_a = ExplicitBus()
    bus_b = ExplicitBus()

    a1 = Agent("a1", bus_a)
    a2 = Agent("a2", bus_a)
    b1 = Agent("b1", bus_b)
    b2 = Agent("b2", bus_b)

    for agent in (a1, a2, b1, b2):
        agent.listen("task")

    a1.announce("task", "only-on-bus-a")
    b1.announce("task", "only-on-bus-b")

    # bus_a traffic stays on a*; bus_b traffic stays on b* — no cross-talk.
    return list(a1.inbox), list(a2.inbox), list(b1.inbox), list(b2.inbox)


def main() -> None:
    print("=== 1) Classic singleton: ProcessEventBus (process-wide uniqueness) ===")
    alpha_inbox, beta_inbox = run_singleton_path()
    print(f"  alpha inbox: {alpha_inbox}")
    print(f"  beta  inbox: {beta_inbox}")
    print("  → both agents share traffic via get_instance()")

    print()
    print("=== 2) When-not: ExplicitBus via composition root (test isolation) ===")
    a1_i, a2_i, b1_i, b2_i = run_when_not_path()
    print(f"  a1 inbox: {a1_i}")
    print(f"  a2 inbox: {a2_i}")
    print(f"  b1 inbox: {b1_i}")
    print(f"  b2 inbox: {b2_i}")
    print("  → separate buses: a* and b* do NOT share traffic")
    print()
    print("OK: singleton demo (classic + when-not)")


if __name__ == "__main__":
    main()
