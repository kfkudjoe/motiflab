"""Tests for Bridge demo — MissionChannel × LinkTransport independence."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Host pytest runs from repo root; demo package is sibling of tests/.
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    BulkChannel,
    MeshTransport,
    MissionChannel,
    PriorityChannel,
    UhfTransport,
    main,
    wire,
)


def test_priority_over_uhf_frames_p1() -> None:
    uhf = UhfTransport()
    ch = PriorityChannel(uhf)
    receipt = ch.send_order("seize ridge")
    assert "uhf:tx" in receipt
    assert "P1|seize ridge" in receipt
    assert uhf.sent == ["P1|seize ridge"]


def test_bulk_over_mesh_frames_bulk() -> None:
    mesh = MeshTransport()
    ch = BulkChannel(mesh)
    receipt = ch.send_order("upload map tile-9")
    assert "mesh:relay" in receipt
    assert "BULK|upload map tile-9" in receipt
    assert mesh.sent == ["BULK|upload map tile-9"]


def test_abstraction_independent_of_implementor() -> None:
    """Same refined channel works with either transport (Bridge force)."""
    order = "advance checkpoint-B"
    p_uhf = PriorityChannel(UhfTransport())
    p_mesh = PriorityChannel(MeshTransport())
    r1 = p_uhf.send_order(order)
    r2 = p_mesh.send_order(order)
    # framing policy identical (P1|…); medium receipt differs
    assert "P1|advance checkpoint-B" in r1
    assert "P1|advance checkpoint-B" in r2
    assert "uhf:" in r1 and "mesh:" in r2


def test_implementor_independent_of_abstraction() -> None:
    """Same transport serves both refined channels without branching."""
    uhf = UhfTransport()
    PriorityChannel(uhf).send_order("hot")
    BulkChannel(uhf).send_order("cold")
    assert uhf.sent == ["P1|hot", "BULK|cold"]


def test_all_four_wire_combos() -> None:
    """Cartesian product: priority|bulk × uhf|mesh — no hierarchy explosion."""
    seen: list[tuple[str, str]] = []
    for channel_kind in ("priority", "bulk"):
        for transport_name in ("uhf", "mesh"):
            ch = wire(channel_kind, transport_name)
            assert isinstance(ch, MissionChannel)
            assert ch.kind == channel_kind
            assert ch.transport.name == transport_name
            receipt = ch.send_order("ping")
            prefix = "P1|" if channel_kind == "priority" else "BULK|"
            assert prefix + "ping" in receipt
            assert transport_name in receipt
            seen.append((channel_kind, transport_name))
    assert len(seen) == 4


def test_status_reports_channel_and_transport() -> None:
    ch = BulkChannel(MeshTransport())
    ch.send_order("telemetry dump")
    st = ch.status()
    assert "channel=bulk" in st
    assert "transport=mesh" in st
    assert "frames_sent=1" in st


def test_send_order_rejects_empty() -> None:
    ch = PriorityChannel(UhfTransport())
    with pytest.raises(ValueError, match="non-empty"):
        ch.send_order("  ")
    with pytest.raises(ValueError, match="non-empty"):
        BulkChannel(MeshTransport()).send_order("")


def test_wire_unknown_raises() -> None:
    with pytest.raises(ValueError, match="unknown transport"):
        wire("priority", "satellite")
    with pytest.raises(ValueError, match="unknown channel"):
        wire("secure", "uhf")


def test_transports_are_link_transport_protocol() -> None:
    from motiflab_demo.demo import LinkTransport

    assert isinstance(UhfTransport(), LinkTransport)
    assert isinstance(MeshTransport(), LinkTransport)


def test_main_prints_combos_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Bridge" in out
    assert "Bridge ≠ Adapter" in out or "Name wall" in out
    assert "priority" in out and "bulk" in out
    assert "uhf" in out and "mesh" in out
    assert "OK: bridge demo" in out
