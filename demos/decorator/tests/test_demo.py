"""Tests for Decorator · agent message pipeline (GoF, not @syntax)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/decorator/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    AuthHandler,
    CoreHandler,
    LoggingHandler,
    MessageHandler,
    ThrottleHandler,
    main,
    stack_pipeline,
)


def test_core_handler_acks_payload() -> None:
    h = CoreHandler()
    assert h.handle("hello") == "core:ack:hello"
    with pytest.raises(ValueError, match="non-empty"):
        h.handle("   ")


def test_logging_handler_records_in_out() -> None:
    trail: list[str] = []
    h = LoggingHandler(CoreHandler(), log=trail)
    assert h.handle("x") == "core:ack:x"
    assert trail == ["IN:x", "OUT:core:ack:x"]


def test_auth_handler_accepts_allowed_token() -> None:
    h = AuthHandler(CoreHandler(), allowed={"tok-a"})
    assert h.handle("token:tok-a|payload") == "core:ack:payload"


def test_auth_handler_denies_bad_or_missing_token() -> None:
    h = AuthHandler(CoreHandler(), allowed={"tok-a"})
    assert h.handle("token:evil|payload") == "DENIED:unauthorized"
    assert h.handle("no-prefix") == "DENIED:unauthorized"
    assert h.handle("token:|empty") == "DENIED:unauthorized"
    assert h.handle("token:tok-a-missing-bar") == "DENIED:unauthorized"


def test_auth_denial_does_not_invoke_inner() -> None:
    trail: list[str] = []
    # Log is inside auth so only successful path would see core — place log
    # under auth to prove short-circuit.
    inner = LoggingHandler(CoreHandler(), log=trail)
    h = AuthHandler(inner, allowed={"ok"})
    assert h.handle("token:nope|m") == "DENIED:unauthorized"
    assert trail == []


def test_throttle_allows_then_blocks() -> None:
    h = ThrottleHandler(CoreHandler(), limit=2)
    assert h.handle("a") == "core:ack:a"
    assert h.handle("b") == "core:ack:b"
    assert h.handle("c") == "THROTTLED"
    assert h.used == 2
    assert h.limit == 2


def test_throttle_limit_must_be_positive() -> None:
    with pytest.raises(ValueError, match="limit"):
        ThrottleHandler(CoreHandler(), limit=0)


def test_auth_allowed_must_be_non_empty() -> None:
    with pytest.raises(ValueError, match="allowed"):
        AuthHandler(CoreHandler(), allowed=set())


def test_decorators_are_message_handlers() -> None:
    core = CoreHandler()
    stacked = LoggingHandler(
        AuthHandler(
            ThrottleHandler(core, limit=5),
            allowed={"t"},
        )
    )
    assert isinstance(core, MessageHandler)
    assert isinstance(stacked, MessageHandler)


def test_stack_order_logging_auth_throttle_core() -> None:
    """Full stack: log every attempt; auth first; throttle only after auth."""
    pipeline, trail = stack_pipeline(allowed={"agent-alpha"}, throttle_limit=2)

    assert pipeline.handle("token:agent-alpha|one") == "core:ack:one"
    assert pipeline.handle("token:agent-alpha|two") == "core:ack:two"
    assert pipeline.handle("token:agent-alpha|three") == "THROTTLED"
    assert pipeline.handle("token:bad|x") == "DENIED:unauthorized"
    assert pipeline.handle("raw") == "DENIED:unauthorized"

    # Logging is outermost: every call appears as IN, including denials.
    assert trail[0] == "IN:token:agent-alpha|one"
    assert "OUT:core:ack:one" in trail
    assert "OUT:THROTTLED" in trail
    assert "OUT:DENIED:unauthorized" in trail
    assert trail.count("IN:token:bad|x") == 1


def test_stackable_without_core_logging_auth_throttle_subclass() -> None:
    """
    Teaching point: compose wrappers; do not invent CoreLoggingAuthThrottle.
    Different stacks share CoreHandler only — no subclass lattice.
    """
    core = CoreHandler()
    auth_only = AuthHandler(core, allowed={"a"})
    log_auth = LoggingHandler(AuthHandler(CoreHandler(), allowed={"a"}))
    full = LoggingHandler(
        AuthHandler(ThrottleHandler(CoreHandler(), limit=1), allowed={"a"})
    )

    assert auth_only.handle("token:a|m") == "core:ack:m"
    assert log_auth.handle("token:a|m") == "core:ack:m"
    assert full.handle("token:a|m") == "core:ack:m"
    assert full.handle("token:a|n") == "THROTTLED"

    # No mega-subclass required: types are the wrappers + CoreHandler.
    assert type(full).__name__ == "LoggingHandler"
    assert type(auth_only).__name__ == "AuthHandler"
    assert not hasattr(CoreHandler, "with_logging_auth_throttle")


def test_decorators_stack_any_message_handler() -> None:
    """Each decorator wraps *any* MessageHandler, including other decorators."""
    trail: list[str] = []
    # Throttle outside auth: denied still consumes a throttle slot if we reverse
    # order — document that order is a composition choice.
    h = ThrottleHandler(
        AuthHandler(LoggingHandler(CoreHandler(), log=trail), allowed={"t"}),
        limit=1,
    )
    assert h.handle("token:t|ok") == "core:ack:ok"
    assert h.handle("token:t|again") == "THROTTLED"
    # Second call never reaches logging/auth.
    assert trail == ["IN:ok", "OUT:core:ack:ok"]


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Decorator pattern ≠ Python @decorator syntax" in out
    assert "OK: decorator demo" in out
    assert "DENIED" in out
    assert "THROTTLED" in out
