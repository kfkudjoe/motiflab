"""Tests for Prototype · PeerNode clone registry."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

# Allow `pytest demos/prototype/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import PeerNode, PrototypeRegistry, default_registry, main  # noqa: E402


def test_default_registry_has_relay_and_edge() -> None:
    reg = default_registry()
    assert reg.names() == ["edge", "relay"]
    relay = reg.get("relay")
    edge = reg.get("edge")
    assert relay.role == "relay"
    assert edge.role == "edge"
    assert relay.bootstrapped and edge.bootstrapped
    assert "relay" in relay.crypto_profile
    assert "edge" in edge.crypto_profile
    assert len(relay.routing_table_seed) >= 1
    assert len(edge.routing_table_seed) >= 1


def test_spawn_tweaks_identity_only() -> None:
    reg = default_registry()
    proto = reg.get("relay")
    node = reg.spawn("relay", peer_id="r-9", listen_hint="192.168.1.9:7000")
    assert node.peer_id == "r-9"
    assert node.listen_hint == "192.168.1.9:7000"
    assert node.role == proto.role
    assert node.crypto_profile == proto.crypto_profile
    assert node.routing_table_seed == proto.routing_table_seed
    # prototype identity unchanged
    assert proto.peer_id == "proto-relay"
    assert proto.listen_hint == "0.0.0.0:7000"


def test_clone_is_independent_of_prototype() -> None:
    reg = default_registry()
    proto = reg.get("edge")
    clone = proto.clone()
    clone.peer_id = "edge-x"
    clone.listen_hint = "1.2.3.4:55"
    clone.routing_table_seed.append("mutated.mesh:1")
    clone.crypto_profile = "tampered"

    assert proto.peer_id == "proto-edge"
    assert proto.listen_hint == "0.0.0.0:0"
    assert "mutated.mesh:1" not in proto.routing_table_seed
    assert proto.crypto_profile != "tampered"


def test_sibling_clones_are_independent() -> None:
    reg = default_registry()
    a = reg.spawn("relay", peer_id="a", listen_hint="10.0.0.1:7000")
    b = reg.spawn("relay", peer_id="b", listen_hint="10.0.0.2:7000")
    a.routing_table_seed.append("only-a")
    a.peer_id = "a-mutated"
    assert "only-a" not in b.routing_table_seed
    assert b.peer_id == "b"
    assert reg.get("relay").peer_id == "proto-relay"
    assert "only-a" not in reg.get("relay").routing_table_seed


def test_clone_uses_deepcopy_semantics() -> None:
    seed = ["s1", "s2"]
    node = PeerNode.bootstrap(
        role="relay",
        crypto_profile="profile-v1",
        routing_table_seed=seed,
    )
    c = node.clone()
    assert c is not node
    assert c.routing_table_seed is not node.routing_table_seed
    assert c.routing_table_seed == node.routing_table_seed
    # original list passed in was copied at bootstrap too
    seed.append("external")
    assert "external" not in node.routing_table_seed


def test_unknown_prototype_raises() -> None:
    reg = default_registry()
    with pytest.raises(KeyError, match="unknown prototype"):
        reg.get("missing")
    with pytest.raises(KeyError, match="unknown prototype"):
        reg.spawn("missing", peer_id="x", listen_hint="y")


def test_register_requires_bootstrapped() -> None:
    reg = PrototypeRegistry()
    raw = PeerNode(
        role="x",
        crypto_profile="p",
        routing_table_seed=[],
        bootstrapped=False,
    )
    with pytest.raises(ValueError, match="bootstrapped"):
        reg.register("x", raw)


def test_bootstrap_rejects_empty_crypto() -> None:
    with pytest.raises(ValueError, match="crypto_profile"):
        PeerNode.bootstrap(role="relay", crypto_profile="  ")


def test_main_runs() -> None:
    main()  # prints + internal asserts


def test_copy_module_available_for_clone() -> None:
    # document that stdlib copy is the clone engine
    n = PeerNode.bootstrap(role="edge", crypto_profile="p", routing_table_seed=["a"])
    assert copy.deepcopy(n).routing_table_seed == ["a"]
