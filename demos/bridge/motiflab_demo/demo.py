"""
Bridge — multi-agent mission comms over independent link transports.

Name wall: Bridge ≠ Adapter.
  - Bridge: split a monolithic hierarchy so *abstraction* (how orders are
    framed / prioritized) and *implementor* (how bits move on the wire) can
    vary independently. Both sides grow without combinatorial explosion.
  - Adapter: wrap a *foreign* API so it matches a client-expected interface.
    One-way shape conversion, not two hierarchies bridged by composition.

Structure (GoF-style):
  Abstraction         → MissionChannel   (send_order · status)
  RefinedAbstraction  → PriorityChannel, BulkChannel
  Implementor         → LinkTransport    (deliver · probe)
  ConcreteImplementor → UhfTransport, MeshTransport

Force: compose any refined channel with any transport at construction time;
clients depend on MissionChannel, not on UHF vs mesh details.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Protocol, runtime_checkable


# --- Implementor -------------------------------------------------------------


@runtime_checkable
class LinkTransport(Protocol):
    """
    Implementor: physical / logical link that moves framed payloads.

    Concrete transports own medium-specific delivery; channels never branch
    on transport type — they only call deliver / probe.
    """

    name: str

    def deliver(self, framed: str) -> str:
        """Ship a pre-framed payload; return a delivery receipt line."""
        ...

    def probe(self) -> str:
        """Link health / medium status string."""
        ...


# --- Concrete implementors ---------------------------------------------------


class UhfTransport:
    """ConcreteImplementor — short-range UHF burst link."""

    name = "uhf"

    def __init__(self) -> None:
        self._sent: List[str] = []

    def deliver(self, framed: str) -> str:
        self._sent.append(framed)
        return f"uhf:tx ok frames={len(self._sent)} payload={framed!r}"

    def probe(self) -> str:
        return f"uhf:link up rssi=-62dBm frames_sent={len(self._sent)}"

    @property
    def sent(self) -> List[str]:
        return list(self._sent)


class MeshTransport:
    """ConcreteImplementor — multi-hop mesh relay."""

    name = "mesh"

    def __init__(self) -> None:
        self._sent: List[str] = []
        self._hops: int = 3

    def deliver(self, framed: str) -> str:
        self._sent.append(framed)
        return (
            f"mesh:relay hops={self._hops} frames={len(self._sent)} "
            f"payload={framed!r}"
        )

    def probe(self) -> str:
        return (
            f"mesh:link up peers=4 hops={self._hops} "
            f"frames_sent={len(self._sent)}"
        )

    @property
    def sent(self) -> List[str]:
        return list(self._sent)


# --- Abstraction -------------------------------------------------------------


class MissionChannel(ABC):
    """
    Abstraction: mission-facing order channel.

    Holds a LinkTransport implementor. Subclasses refine *how* orders are
    framed; the transport decides *how* they move. Swap transport without
    changing channel logic (and vice versa).
    """

    def __init__(self, transport: LinkTransport) -> None:
        self._transport = transport

    @property
    def transport(self) -> LinkTransport:
        return self._transport

    @property
    def kind(self) -> str:
        """Refined channel kind label (priority | bulk | base)."""
        return "base"

    @abstractmethod
    def send_order(self, order: str) -> str:
        """Frame and send a mission order; return transport receipt."""

    def status(self) -> str:
        """Channel + link status (does not depend on transport subclass)."""
        link = self._transport.probe()
        return f"channel={self.kind} transport={self._transport.name} | {link}"


# --- Refined abstractions ----------------------------------------------------


class PriorityChannel(MissionChannel):
    """
    RefinedAbstraction — high-priority orders.

    Frames with P1 prefix and single-shot delivery. Same transport surface as
    BulkChannel; only framing / policy differs.
    """

    @property
    def kind(self) -> str:
        return "priority"

    def send_order(self, order: str) -> str:
        if not order or not order.strip():
            raise ValueError("order must be non-empty")
        framed = f"P1|{order.strip()}"
        return self._transport.deliver(framed)


class BulkChannel(MissionChannel):
    """
    RefinedAbstraction — bulk / low-priority traffic.

    Frames with BULK prefix; suitable for logs, maps, non-urgent tasking.
    Composes with the same LinkTransport implementors as PriorityChannel.
    """

    @property
    def kind(self) -> str:
        return "bulk"

    def send_order(self, order: str) -> str:
        if not order or not order.strip():
            raise ValueError("order must be non-empty")
        framed = f"BULK|{order.strip()}"
        return self._transport.deliver(framed)


# --- Composition helper (demo force: independent axes) -----------------------


def wire(channel_kind: str, transport_name: str) -> MissionChannel:
    """
    Composition root: pick refined abstraction × concrete implementor.

    Demonstrates the Bridge force — axes multiply independently:
      PriorityChannel|BulkChannel  ×  UhfTransport|MeshTransport
    """
    transport: LinkTransport
    if transport_name == "uhf":
        transport = UhfTransport()
    elif transport_name == "mesh":
        transport = MeshTransport()
    else:
        raise ValueError(f"unknown transport: {transport_name!r}")

    if channel_kind == "priority":
        return PriorityChannel(transport)
    if channel_kind == "bulk":
        return BulkChannel(transport)
    raise ValueError(f"unknown channel: {channel_kind!r}")


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Print all four channel × transport combinations."""
    print("Bridge demo · multi-agent MissionChannel × LinkTransport")
    print("Name wall: Bridge ≠ Adapter (split hierarchy, not foreign API wrap)")
    print()

    combos = (
        ("priority", "uhf"),
        ("priority", "mesh"),
        ("bulk", "uhf"),
        ("bulk", "mesh"),
    )
    for channel_kind, transport_name in combos:
        ch = wire(channel_kind, transport_name)
        receipt = ch.send_order(f"hold grid-{channel_kind[0]}{transport_name[0]}")
        print(f"{channel_kind:8} + {transport_name:4} → {receipt}")
        print(f"         status: {ch.status()}")

    print()
    print("OK: bridge demo (abstraction ⊥ implementor)")


if __name__ == "__main__":
    main()
