"""
Mediator — multi-agent OpsHub (colleagues communicate only via the hub).

Name wall: Mediator ≠ Observer
  - Mediator: centralizes *interaction between colleagues*. Scout does not
    hold a Striker or Logistics reference. request_support / report_contact
    go through OpsHub, which owns routing and side effects. No peer mesh.
  - Observer: pub/sub of *subject state*. A subject notifies many observers
    when its own state changes. That is one-to-many state broadcast — not a
    hub that coordinates peer collaboration protocols.

Structure (GoF-style):
  Mediator   → OpsHub (register, report_contact, request_support)
  Colleague  → AgentColleague base (holds hub ref only; never peer refs)
  Concrete   → Scout, Striker, Logistics
"""

from __future__ import annotations

from abc import ABC
from typing import Dict, List, Optional, Protocol, runtime_checkable


# --- Mediator surface --------------------------------------------------------


@runtime_checkable
class Mediator(Protocol):
    """Hub API colleagues depend on — not each other."""

    def report_contact(self, from_id: str, contact: str) -> List[str]: ...

    def request_support(self, from_id: str, kind: str) -> str: ...


# --- Colleague base (hub only; no mesh) --------------------------------------


class AgentColleague(ABC):
    """
    Colleague: knows the mediator (OpsHub), never peer agent ids as call targets.

    Subclasses push domain events through the hub; they do not import or
    invoke Scout / Striker / Logistics directly.
    """

    def __init__(self, agent_id: str, hub: Optional[Mediator] = None) -> None:
        if not agent_id or not agent_id.strip():
            raise ValueError("agent_id must be non-empty")
        self.agent_id = agent_id.strip()
        self._hub = hub
        self.inbox: List[str] = []

    def bind(self, hub: Mediator) -> None:
        """Attach to a hub after construction (registration handshake)."""
        if hub is None:
            raise TypeError("hub required")
        self._hub = hub

    @property
    def hub(self) -> Mediator:
        if self._hub is None:
            raise RuntimeError(f"{self.agent_id} is not bound to an OpsHub")
        return self._hub

    def receive(self, message: str) -> None:
        """Hub-only delivery path; peers never call this on each other."""
        if not message or not message.strip():
            raise ValueError("message must be non-empty")
        self.inbox.append(message.strip())


# --- Concrete colleagues -----------------------------------------------------


class Scout(AgentColleague):
    """Recon agent: reports contacts through the hub; never calls Striker."""

    def report_contact(self, contact: str) -> List[str]:
        if not contact or not contact.strip():
            raise ValueError("contact must be non-empty")
        return self.hub.report_contact(self.agent_id, contact.strip())


class Striker(AgentColleague):
    """Strike agent: engages contacts relayed by the hub; may request support."""

    def engage(self, contact: str) -> str:
        if not contact or not contact.strip():
            raise ValueError("contact must be non-empty")
        line = f"ENGAGE:{contact.strip()}"
        self.receive(line)
        return line

    def request_support(self, kind: str) -> str:
        if not kind or not kind.strip():
            raise ValueError("kind must be non-empty")
        return self.hub.request_support(self.agent_id, kind.strip())


class Logistics(AgentColleague):
    """Supply agent: fulfills support kinds routed by the hub only."""

    def fulfill(self, kind: str, requester_id: str) -> str:
        if not kind or not kind.strip():
            raise ValueError("kind must be non-empty")
        if not requester_id or not requester_id.strip():
            raise ValueError("requester_id must be non-empty")
        line = f"SUPPLY:{kind.strip()}→{requester_id.strip()}"
        self.receive(line)
        return line


# --- Concrete mediator -------------------------------------------------------


class OpsHub:
    """
    Mediator: single interaction hub for Scout / Striker / Logistics.

    Colleagues register by role. report_contact and request_support are the
    only collaboration verbs — the hub decides who is notified and how.
    Colleagues never hold peer references (no mesh).
    """

    def __init__(self) -> None:
        self._by_id: Dict[str, AgentColleague] = {}
        self.audit: List[str] = []

    def register(self, colleague: AgentColleague) -> None:
        """Bind colleague to this hub and index by agent_id."""
        if colleague is None:
            raise TypeError("colleague required")
        if colleague.agent_id in self._by_id:
            raise ValueError(f"duplicate agent_id: {colleague.agent_id!r}")
        colleague.bind(self)
        self._by_id[colleague.agent_id] = colleague
        self.audit.append(f"REGISTER:{colleague.agent_id}")

    def get(self, agent_id: str) -> AgentColleague:
        try:
            return self._by_id[agent_id]
        except KeyError as exc:
            raise KeyError(f"unknown agent_id: {agent_id!r}") from exc

    def report_contact(self, from_id: str, contact: str) -> List[str]:
        """
        Scout (or any reporter) → hub → every registered Striker engages.

        Returns the engage lines produced. Reporter is not required to know
        striker ids; the hub owns the fan-out.
        """
        if from_id not in self._by_id:
            raise KeyError(f"unknown agent_id: {from_id!r}")
        if not contact or not contact.strip():
            raise ValueError("contact must be non-empty")
        contact = contact.strip()
        self.audit.append(f"CONTACT:{from_id}:{contact}")

        results: List[str] = []
        for agent in self._by_id.values():
            if isinstance(agent, Striker):
                results.append(agent.engage(contact))
        return results

    def request_support(self, from_id: str, kind: str) -> str:
        """
        Striker (or any requester) → hub → first Logistics fulfills.

        Requester never addresses Logistics by id; hub selects the supplier.
        """
        if from_id not in self._by_id:
            raise KeyError(f"unknown agent_id: {from_id!r}")
        if not kind or not kind.strip():
            raise ValueError("kind must be non-empty")
        kind = kind.strip()
        self.audit.append(f"SUPPORT:{from_id}:{kind}")

        for agent in self._by_id.values():
            if isinstance(agent, Logistics):
                return agent.fulfill(kind, from_id)
        raise RuntimeError("no Logistics colleague registered")


# --- Composition helper ------------------------------------------------------


def build_ops_cell(
    *,
    scout_id: str = "scout-1",
    striker_id: str = "striker-1",
    logistics_id: str = "logistics-1",
) -> tuple[OpsHub, Scout, Striker, Logistics]:
    """Wire one OpsHub cell: three colleagues, hub-only links (no peer mesh)."""
    hub = OpsHub()
    scout = Scout(scout_id)
    striker = Striker(striker_id)
    logistics = Logistics(logistics_id)
    hub.register(scout)
    hub.register(striker)
    hub.register(logistics)
    return hub, scout, striker, logistics


# --- CLI ---------------------------------------------------------------------


def main() -> None:
    print("Mediator demo · multi-agent OpsHub")
    print(
        "Name wall: Mediator ≠ Observer "
        "(centralize colleague interaction, not pub/sub of subject state)"
    )
    print()

    hub, scout, striker, logistics = build_ops_cell()

    # 1) Scout reports contact — never calls Striker directly.
    engage_lines = scout.report_contact("hostile-grid-B4")
    print(f"  scout.report_contact → {engage_lines}")
    print(f"  striker.inbox        → {striker.inbox}")

    # 2) Striker requests support — never calls Logistics directly.
    supply = striker.request_support("resupply-ammo")
    print(f"  striker.request_support → {supply!r}")
    print(f"  logistics.inbox         → {logistics.inbox}")

    print()
    print("hub audit:")
    for line in hub.audit:
        print(f"  {line}")

    print()
    print("Colleagues hold only the OpsHub reference — no Scout↔Striker mesh.")
    print("OK: mediator demo (OpsHub · no peer mesh)")


if __name__ == "__main__":
    main()
