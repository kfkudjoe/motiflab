"""
Decorator — agent message pipeline (cross-cutting concerns around a core handler).

Name wall: Decorator pattern ≠ Python @decorator syntax.
  - GoF Decorator: objects that implement the same Component interface and wrap
    another Component, adding behavior before/after the delegate call. Stackable
    at runtime via composition (Logging(Auth(Throttle(Core())))).
  - Python @decorator: function/class wrappers applied with the ``@`` syntax at
    definition time. Related idea (wrap a callable) but not the structural
    pattern demonstrated here.

Why not subclass explosion:
  CoreLoggingAuthThrottle, CoreLoggingAuth, CoreAuthThrottle, … grow as 2^N
  subclasses. Decorators compose N independent wrappers without that lattice.

Structure (GoF):
  Component          → MessageHandler.handle(msg) -> str
  ConcreteComponent  → CoreHandler
  Decorators         → LoggingHandler, AuthHandler, ThrottleHandler
                       (each wrap any MessageHandler; stackable)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Set


# --- Component ---------------------------------------------------------------


class MessageHandler(ABC):
    """Component: process one agent message; return a response string."""

    @abstractmethod
    def handle(self, msg: str) -> str:
        """Handle *msg*; return a status / reply line."""


# --- Concrete component ------------------------------------------------------


class CoreHandler(MessageHandler):
    """
    Leaf handler — pure business step for the agent pipeline.

    No logging, auth, or throttling here; those concerns attach via decorators.
    """

    def handle(self, msg: str) -> str:
        body = msg.strip()
        if not body:
            raise ValueError("message must be non-empty")
        return f"core:ack:{body}"


# --- Base decorator (optional shared wrap; subclasses may also wrap directly) -


class _HandlerDecorator(MessageHandler):
    """
    Shared wrap holder. Subclasses override handle() and call through
    ``self._inner``. Not a Python ``@decorator`` — a GoF wrapping object.
    """

    def __init__(self, inner: MessageHandler) -> None:
        if inner is None:
            raise TypeError("inner MessageHandler required")
        self._inner = inner

    def handle(self, msg: str) -> str:
        return self._inner.handle(msg)


# --- Concrete decorators -----------------------------------------------------


class LoggingHandler(_HandlerDecorator):
    """
    Records IN/OUT lines for each call, then delegates.

    *log* is injectable so tests and main() can inspect the trail without I/O.
    """

    def __init__(
        self,
        inner: MessageHandler,
        log: Optional[List[str]] = None,
    ) -> None:
        super().__init__(inner)
        self.log: List[str] = log if log is not None else []

    def handle(self, msg: str) -> str:
        self.log.append(f"IN:{msg}")
        result = self._inner.handle(msg)
        self.log.append(f"OUT:{result}")
        return result


class AuthHandler(_HandlerDecorator):
    """
    Requires messages of the form ``token:TOKEN|payload``.

    TOKEN must be in *allowed*. On failure returns a DENIED line and does not
    call the inner handler (short-circuit).
    """

    def __init__(
        self,
        inner: MessageHandler,
        *,
        allowed: Set[str],
    ) -> None:
        super().__init__(inner)
        if not allowed:
            raise ValueError("allowed token set must be non-empty")
        self._allowed = set(allowed)

    def handle(self, msg: str) -> str:
        token, payload = _split_auth(msg)
        if token is None or token not in self._allowed:
            return "DENIED:unauthorized"
        return self._inner.handle(payload)


class ThrottleHandler(_HandlerDecorator):
    """
    Allows at most *limit* successful passes through this decorator.

    Further calls return THROTTLED without invoking the inner handler.
    Count is per-instance (composition root decides scope).
    """

    def __init__(self, inner: MessageHandler, *, limit: int) -> None:
        super().__init__(inner)
        if limit < 1:
            raise ValueError("limit must be >= 1")
        self._limit = limit
        self._used = 0

    @property
    def used(self) -> int:
        return self._used

    @property
    def limit(self) -> int:
        return self._limit

    def handle(self, msg: str) -> str:
        if self._used >= self._limit:
            return "THROTTLED"
        self._used += 1
        return self._inner.handle(msg)


def _split_auth(msg: str) -> tuple[Optional[str], str]:
    """Parse ``token:TOKEN|payload``; return (token, payload) or (None, msg)."""
    if not msg.startswith("token:"):
        return None, msg
    rest = msg[len("token:") :]
    if "|" not in rest:
        return None, msg
    token, payload = rest.split("|", 1)
    token = token.strip()
    if not token:
        return None, msg
    return token, payload


# --- Composition helpers (demo surface) --------------------------------------


def stack_pipeline(
    *,
    allowed: Set[str],
    throttle_limit: int,
    log: Optional[List[str]] = None,
) -> tuple[MessageHandler, List[str]]:
    """
    Compose Logging → Auth → Throttle → Core (outermost first).

    Order: log sees every attempt; auth gates before throttle counts a pass
    that will run core; throttle limits authenticated traffic only when placed
    inside auth (as here).
    """
    trail: List[str] = log if log is not None else []
    core: MessageHandler = CoreHandler()
    throttled: MessageHandler = ThrottleHandler(core, limit=throttle_limit)
    authed: MessageHandler = AuthHandler(throttled, allowed=allowed)
    logged: MessageHandler = LoggingHandler(authed, log=trail)
    return logged, trail


# --- CLI ---------------------------------------------------------------------


def main() -> None:
    print("Decorator demo · agent message pipeline")
    print("Name wall: Decorator pattern ≠ Python @decorator syntax")
    print()

    # Stack at composition time — no CoreLoggingAuthThrottle subclass lattice.
    pipeline, trail = stack_pipeline(
        allowed={"agent-alpha", "agent-beta"},
        throttle_limit=2,
    )

    samples = [
        "token:agent-alpha|ping-1",
        "token:agent-alpha|ping-2",
        "token:agent-alpha|ping-3",  # throttle after 2
        "token:evil|pwn",  # denied
        "raw-no-token",  # denied
    ]
    for s in samples:
        print(f"  handle({s!r}) → {pipeline.handle(s)!r}")

    print()
    print("log trail:")
    for line in trail:
        print(f"  {line}")

    # Contrast: same CoreHandler, different stack order / subset — still no
    # new Core* subclass. e.g. Auth-only wrap for an internal trusted path.
    internal = AuthHandler(CoreHandler(), allowed={"agent-alpha"})
    print()
    print(f"  internal Auth-only: {internal.handle('token:agent-alpha|status')!r}")
    print()
    print("OK: decorator demo (stackable · no subclass explosion)")


if __name__ == "__main__":
    main()
