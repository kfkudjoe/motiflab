"""
Chain of Responsibility — C2 alert escalation (LocalWatch → SectorOps → CommandPost).

Name wall: Chain of Responsibility ≠ Decorator / Pipeline.
  - CoR: a linked chain of handlers; the *first* that can handle the request
    stops the chain (or explicitly escalates). Client does not know which
    node will answer; coupling is only to the Handler head.
  - Decorator: every wrapper runs and adds behavior around an inner component
    (stack always participates). Primary force is layered behavior, not
    exclusive ownership of a request by one link.

Structure (GoF):
  Handler (abstract) → set_next / handle; template escalate-or-process
  ConcreteHandlers   → LocalWatch, SectorOps, CommandPost (severity gates)
  Request            → Alert(severity, text)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
from typing import List, Optional


# --- Request -----------------------------------------------------------------


class Severity(IntEnum):
    """Alert severity; higher values escalate further up the C2 chain."""

    ROUTINE = 1
    ELEVATED = 2
    CRITICAL = 3


@dataclass(frozen=True)
class Alert:
    """C2 alert request passed along the handler chain."""

    severity: Severity
    text: str

    def __post_init__(self) -> None:
        if not isinstance(self.severity, Severity):
            raise TypeError("severity must be a Severity enum member")
        body = self.text.strip() if self.text else ""
        if not body:
            raise ValueError("alert text must be non-empty")


# --- Handler base ------------------------------------------------------------


class Handler(ABC):
    """
    Abstract handler: link via set_next; handle either processes or escalates.

    First concrete handler that can_handle(alert) stops the chain. Otherwise
    the request is passed to _next (escalation). Terminal with no next returns
    an unhandled result rather than raising.
    """

    def __init__(self) -> None:
        self._next: Optional[Handler] = None
        self.handled: List[Alert] = []

    def set_next(self, handler: Handler) -> Handler:
        """Link *handler* as successor; return *handler* for fluent chaining."""
        if handler is None:
            raise TypeError("handler required")
        self._next = handler
        return handler

    @property
    def next(self) -> Optional[Handler]:
        return self._next

    def handle(self, alert: Alert) -> str:
        """Process if able; else escalate to next; else unhandled."""
        if self.can_handle(alert):
            self.handled.append(alert)
            return self.process(alert)
        if self._next is not None:
            return self._next.handle(alert)
        return f"UNHANDLED:{alert.severity.name}:{alert.text}"

    @abstractmethod
    def can_handle(self, alert: Alert) -> bool:
        """True when this node owns the alert (stops the chain)."""

    @abstractmethod
    def process(self, alert: Alert) -> str:
        """Produce a disposition line for an owned alert."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable node label for demos/tests."""


# --- Concrete handlers (severity ownership) -----------------------------------


class LocalWatch(Handler):
    """Lowest tier: owns ROUTINE only; else escalates."""

    @property
    def name(self) -> str:
        return "LocalWatch"

    def can_handle(self, alert: Alert) -> bool:
        return alert.severity == Severity.ROUTINE

    def process(self, alert: Alert) -> str:
        return f"{self.name}:ACK:{alert.severity.name}:{alert.text}"


class SectorOps(Handler):
    """Mid tier: owns ELEVATED; ROUTINE/CRITICAL pass through if reached."""

    @property
    def name(self) -> str:
        return "SectorOps"

    def can_handle(self, alert: Alert) -> bool:
        return alert.severity == Severity.ELEVATED

    def process(self, alert: Alert) -> str:
        return f"{self.name}:ACK:{alert.severity.name}:{alert.text}"


class CommandPost(Handler):
    """Highest tier: owns CRITICAL (and any residual if used as terminal sink)."""

    def __init__(self, *, catch_all: bool = False) -> None:
        """
        *catch_all*: when True, handle any alert that reaches this node
        (terminal sink). Default False: only CRITICAL.
        """
        super().__init__()
        self._catch_all = catch_all

    @property
    def name(self) -> str:
        return "CommandPost"

    def can_handle(self, alert: Alert) -> bool:
        if self._catch_all:
            return True
        return alert.severity == Severity.CRITICAL

    def process(self, alert: Alert) -> str:
        return f"{self.name}:ACK:{alert.severity.name}:{alert.text}"


# --- Composition -------------------------------------------------------------


def build_chain(
    *,
    local: Optional[LocalWatch] = None,
    sector: Optional[SectorOps] = None,
    command: Optional[CommandPost] = None,
) -> Handler:
    """
    Wire LocalWatch → SectorOps → CommandPost; return the head.

    Injectable nodes keep tests free of global state while main() uses defaults.
    """
    head = local if local is not None else LocalWatch()
    mid = sector if sector is not None else SectorOps()
    tail = command if command is not None else CommandPost()
    head.set_next(mid).set_next(tail)
    return head


# --- CLI ---------------------------------------------------------------------


def main() -> None:
    print("Chain of Responsibility demo · C2 alert escalation")
    print("Name wall: CoR ≠ Decorator (first handler that can, stops vs stack)")
    print()

    chain = build_chain()
    samples = [
        Alert(Severity.ROUTINE, "perimeter camera offline"),
        Alert(Severity.ELEVATED, "unknown aircraft in sector"),
        Alert(Severity.CRITICAL, "hostile contact confirmed"),
    ]
    print("=== chain: LocalWatch → SectorOps → CommandPost ===")
    for alert in samples:
        result = chain.handle(alert)
        print(f"  {alert.severity.name:8} {alert.text!r}")
        print(f"    → {result}")

    print()
    print("=== who handled what (first match stops) ===")
    local = LocalWatch()
    sector = SectorOps()
    command = CommandPost()
    local.set_next(sector).set_next(command)
    for alert in samples:
        local.handle(alert)
    print(f"  LocalWatch handled:  {len(local.handled)} ({[a.severity.name for a in local.handled]})")
    print(f"  SectorOps handled:   {len(sector.handled)} ({[a.severity.name for a in sector.handled]})")
    print(f"  CommandPost handled: {len(command.handled)} ({[a.severity.name for a in command.handled]})")
    print()
    print("OK: chain-of-responsibility demo (C2 alerts · escalate or stop)")


if __name__ == "__main__":
    main()
