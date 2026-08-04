"""Prototype pattern · P2P swarm PeerNode.

Costly bootstrap (crypto profile, routing seed, role) lives on named prototypes.
Clients clone() and only tweak peer_id / listen_hint — no full re-bootstrap.
Clones are independent: mutating one never mutates the prototype or siblings.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field


@dataclass
class PeerNode:
    """Peer configuration. Prototypes hold shared expensive state; clones customize identity."""

    role: str
    crypto_profile: str
    routing_table_seed: list[str]
    peer_id: str = ""
    listen_hint: str = ""
    bootstrapped: bool = field(default=False, repr=False)

    def clone(self) -> PeerNode:
        """Deep copy — routing seed and all fields are independent of the source."""
        return copy.deepcopy(self)

    @classmethod
    def bootstrap(
        cls,
        *,
        role: str,
        crypto_profile: str,
        routing_table_seed: list[str] | None = None,
        peer_id: str = "prototype",
        listen_hint: str = "0.0.0.0:0",
    ) -> PeerNode:
        """Simulate costly one-time bootstrap (crypto material + routing seed)."""
        # Normalize / materialize seed once (stand-in for expensive setup).
        seed = list(routing_table_seed or [])
        profile = crypto_profile.strip()
        if not profile:
            raise ValueError("crypto_profile required")
        if not role:
            raise ValueError("role required")
        return cls(
            role=role,
            crypto_profile=profile,
            routing_table_seed=seed,
            peer_id=peer_id,
            listen_hint=listen_hint,
            bootstrapped=True,
        )


class PrototypeRegistry:
    """Named PeerNode prototypes (e.g. relay, edge)."""

    def __init__(self) -> None:
        self._prototypes: dict[str, PeerNode] = {}

    def register(self, name: str, prototype: PeerNode) -> None:
        if not name:
            raise ValueError("prototype name required")
        if not prototype.bootstrapped:
            raise ValueError(f"prototype {name!r} must be bootstrapped before register")
        self._prototypes[name] = prototype

    def get(self, name: str) -> PeerNode:
        try:
            return self._prototypes[name]
        except KeyError as exc:
            raise KeyError(f"unknown prototype: {name!r}") from exc

    def names(self) -> list[str]:
        return sorted(self._prototypes)

    def spawn(self, name: str, *, peer_id: str, listen_hint: str) -> PeerNode:
        """Clone a named prototype and apply client-specific identity only."""
        node = self.get(name).clone()
        node.peer_id = peer_id
        node.listen_hint = listen_hint
        return node


def default_registry() -> PrototypeRegistry:
    """Build the stock relay / edge prototypes (bootstrap runs once each)."""
    reg = PrototypeRegistry()
    reg.register(
        "relay",
        PeerNode.bootstrap(
            role="relay",
            crypto_profile="x25519+chacha20poly1305/relay-v1",
            routing_table_seed=[
                "bootstrap.mesh:7000",
                "seed-a.mesh:7000",
                "seed-b.mesh:7000",
            ],
            peer_id="proto-relay",
            listen_hint="0.0.0.0:7000",
        ),
    )
    reg.register(
        "edge",
        PeerNode.bootstrap(
            role="edge",
            crypto_profile="x25519+chacha20poly1305/edge-v1",
            routing_table_seed=["relay.mesh:7000"],
            peer_id="proto-edge",
            listen_hint="0.0.0.0:0",
        ),
    )
    return reg


def main() -> None:
    reg = default_registry()
    print("pattern: Prototype · domain: P2P PeerNode swarm")
    print("prototypes:", ", ".join(reg.names()))

    a = reg.spawn("relay", peer_id="relay-01", listen_hint="10.0.0.1:7000")
    b = reg.spawn("relay", peer_id="relay-02", listen_hint="10.0.0.2:7000")
    e = reg.spawn("edge", peer_id="edge-aa", listen_hint="127.0.0.1:9100")

    # Mutate clone A only — prototype and sibling B must stay intact.
    a.routing_table_seed.append("extra.mesh:7000")

    proto = reg.get("relay")
    print(f"clone A  peer_id={a.peer_id} listen={a.listen_hint} seed={a.routing_table_seed}")
    print(f"clone B  peer_id={b.peer_id} listen={b.listen_hint} seed={b.routing_table_seed}")
    print(f"clone E  peer_id={e.peer_id} role={e.role} crypto={e.crypto_profile}")
    print(f"proto    peer_id={proto.peer_id} seed={proto.routing_table_seed}")

    assert "extra.mesh:7000" not in proto.routing_table_seed
    assert "extra.mesh:7000" not in b.routing_table_seed
    assert a.crypto_profile == proto.crypto_profile
    assert a.role == "relay" and e.role == "edge"
    print("OK: independent clones · no re-bootstrap")


if __name__ == "__main__":
    main()
