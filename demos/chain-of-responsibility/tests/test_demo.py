"""Tests for Chain of Responsibility · C2 alert escalation chain."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/chain-of-responsibility/tests` from monorepo root.
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    Alert,
    CommandPost,
    Handler,
    LocalWatch,
    SectorOps,
    Severity,
    build_chain,
    main,
)


def test_alert_requires_non_empty_text() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        Alert(Severity.ROUTINE, "   ")
    with pytest.raises(ValueError, match="non-empty"):
        Alert(Severity.ROUTINE, "")


def test_local_watch_handles_routine_only() -> None:
    h = LocalWatch()
    assert h.can_handle(Alert(Severity.ROUTINE, "ok"))
    assert not h.can_handle(Alert(Severity.ELEVATED, "x"))
    assert not h.can_handle(Alert(Severity.CRITICAL, "x"))
    assert h.handle(Alert(Severity.ROUTINE, "cam-1")) == (
        "LocalWatch:ACK:ROUTINE:cam-1"
    )


def test_sector_ops_handles_elevated() -> None:
    h = SectorOps()
    assert h.handle(Alert(Severity.ELEVATED, "track")) == (
        "SectorOps:ACK:ELEVATED:track"
    )
    # No next → unhandled when severity not owned
    assert h.handle(Alert(Severity.ROUTINE, "noise")).startswith("UNHANDLED:")


def test_command_post_handles_critical() -> None:
    h = CommandPost()
    assert h.handle(Alert(Severity.CRITICAL, "breach")) == (
        "CommandPost:ACK:CRITICAL:breach"
    )


def test_command_post_catch_all_is_terminal_sink() -> None:
    h = CommandPost(catch_all=True)
    assert h.handle(Alert(Severity.ROUTINE, "left-over")) == (
        "CommandPost:ACK:ROUTINE:left-over"
    )


def test_chain_routes_each_severity_to_owning_handler() -> None:
    local = LocalWatch()
    sector = SectorOps()
    command = CommandPost()
    local.set_next(sector).set_next(command)

    assert local.handle(Alert(Severity.ROUTINE, "a")) == "LocalWatch:ACK:ROUTINE:a"
    assert local.handle(Alert(Severity.ELEVATED, "b")) == "SectorOps:ACK:ELEVATED:b"
    assert local.handle(Alert(Severity.CRITICAL, "c")) == "CommandPost:ACK:CRITICAL:c"

    assert len(local.handled) == 1
    assert local.handled[0].text == "a"
    assert len(sector.handled) == 1
    assert sector.handled[0].text == "b"
    assert len(command.handled) == 1
    assert command.handled[0].text == "c"


def test_first_handler_that_can_stops_chain() -> None:
    """Higher nodes never see alerts already owned downstream (lower tier)."""
    local = LocalWatch()
    sector = SectorOps()
    command = CommandPost()
    local.set_next(sector).set_next(command)

    local.handle(Alert(Severity.ROUTINE, "only-local"))
    assert sector.handled == []
    assert command.handled == []


def test_escalation_skips_non_owners() -> None:
    """ELEVATED skips LocalWatch process; CRITICAL skips LocalWatch and SectorOps."""
    local = LocalWatch()
    sector = SectorOps()
    command = CommandPost()
    local.set_next(sector).set_next(command)

    r = local.handle(Alert(Severity.CRITICAL, "c2"))
    assert r == "CommandPost:ACK:CRITICAL:c2"
    assert local.handled == []
    assert sector.handled == []
    assert len(command.handled) == 1


def test_set_next_returns_handler_for_fluent_link() -> None:
    a, b, c = LocalWatch(), SectorOps(), CommandPost()
    linked = a.set_next(b)
    assert linked is b
    assert a.next is b
    b.set_next(c)
    assert b.next is c


def test_set_next_rejects_none() -> None:
    with pytest.raises(TypeError, match="handler"):
        LocalWatch().set_next(None)  # type: ignore[arg-type]


def test_unhandled_when_chain_exhausted() -> None:
    # LocalWatch alone cannot take CRITICAL
    alone = LocalWatch()
    out = alone.handle(Alert(Severity.CRITICAL, "no-tail"))
    assert out == "UNHANDLED:CRITICAL:no-tail"


def test_build_chain_wires_default_tiers() -> None:
    head = build_chain()
    assert isinstance(head, LocalWatch)
    assert isinstance(head.next, SectorOps)
    assert isinstance(head.next.next, CommandPost)
    assert head.next.next.next is None

    assert head.handle(Alert(Severity.ROUTINE, "r")).startswith("LocalWatch:")
    assert head.handle(Alert(Severity.ELEVATED, "e")).startswith("SectorOps:")
    assert head.handle(Alert(Severity.CRITICAL, "c")).startswith("CommandPost:")


def test_handlers_are_handler_subclass() -> None:
    for cls in (LocalWatch, SectorOps, CommandPost):
        assert issubclass(cls, Handler)
        assert isinstance(cls(), Handler)


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Chain of Responsibility" in out
    assert "LocalWatch" in out
    assert "SectorOps" in out
    assert "CommandPost" in out
    assert "OK: chain-of-responsibility demo" in out
    assert "CRITICAL" in out
