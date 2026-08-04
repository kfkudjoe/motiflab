"""
Proxy — multi-agent remote execution control.

Name wall: Proxy ≠ Decorator.
  - Proxy: same subject protocol; controls *access* and/or *lifecycle* of one
    real subject (lazy create, auth gate). Client talks to RemoteAgent;
    proxies stand in for HeavyAgent without changing the operation surface.
  - Decorator: stack additional *behavior* around a component (open-ended
    composition of responsibilities). Primary force is new behavior layers,
    not guarding or delaying the real subject.

Structure (GoF-style):
  Subject   → RemoteAgent protocol (execute)
  Real      → HeavyAgent (costly init; the thing we protect / defer)
  Proxy (1) → VirtualProxy  — create HeavyAgent on first execute only
  Proxy (2) → ProtectionProxy — role/token check before forward
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Subject protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class RemoteAgent(Protocol):
    """Shared surface: client and proxies only depend on execute(cmd)."""

    def execute(self, cmd: str) -> str: ...


# ---------------------------------------------------------------------------
# Real subject — expensive to construct
# ---------------------------------------------------------------------------


class HeavyAgent:
    """
    Real remote agent. Construction is deliberately tallied so VirtualProxy
    can prove it defers init until the first execute().
    """

    init_count: int = 0  # class-level tally for demos/tests

    def __init__(self, agent_id: str) -> None:
        # Simulate expensive resource spin-up (models, connections, etc.).
        HeavyAgent.init_count += 1
        self.agent_id = agent_id
        self.history: List[str] = []

    def execute(self, cmd: str) -> str:
        if not cmd or not cmd.strip():
            raise ValueError("cmd must be non-empty")
        cleaned = cmd.strip()
        self.history.append(cleaned)
        return f"{self.agent_id}:ok:{cleaned}"

    @classmethod
    def _reset_for_tests(cls) -> None:
        cls.init_count = 0


# ---------------------------------------------------------------------------
# (1) VirtualProxy — lazy lifecycle of the real subject
# ---------------------------------------------------------------------------


class VirtualProxy:
    """
    Stands in for HeavyAgent. Does not construct the real agent until the
    first execute() call. Subsequent calls reuse the same real instance.

    Force: control *when* the real subject exists (lifecycle), not add new
    execute semantics (that would lean Decorator).
    """

    def __init__(
        self,
        agent_id: str,
        factory: Optional[Callable[[str], HeavyAgent]] = None,
    ) -> None:
        self._agent_id = agent_id
        self._factory = factory if factory is not None else HeavyAgent
        self._real: Optional[HeavyAgent] = None

    @property
    def real(self) -> Optional[HeavyAgent]:
        """None until first execute — lifecycle is the teaching point."""
        return self._real

    def execute(self, cmd: str) -> str:
        if self._real is None:
            self._real = self._factory(self._agent_id)
        return self._real.execute(cmd)


# ---------------------------------------------------------------------------
# (2) ProtectionProxy — access control before forward
# ---------------------------------------------------------------------------


class AccessDenied(PermissionError):
    """Raised when ProtectionProxy rejects the caller's role/token."""


@dataclass(frozen=True)
class Credentials:
    """Caller identity presented to ProtectionProxy."""

    role: str
    token: str


class ProtectionProxy:
    """
    Guards a held RemoteAgent (HeavyAgent, VirtualProxy, or any subject).
    execute() runs only if credentials.role is allowed *and* token matches.

    Force: control *who* may use the subject (access), not decorate execute
    with stacked behavior composition as the primary model.
    """

    def __init__(
        self,
        subject: RemoteAgent,
        *,
        allowed_roles: frozenset[str],
        expected_token: str,
        credentials: Credentials,
    ) -> None:
        self._subject = subject
        self._allowed_roles = allowed_roles
        self._expected_token = expected_token
        self._credentials = credentials
        self.denied: List[str] = []

    def execute(self, cmd: str) -> str:
        role = self._credentials.role
        token = self._credentials.token
        if role not in self._allowed_roles:
            self.denied.append(cmd)
            raise AccessDenied(
                f"role {role!r} not in allowed {sorted(self._allowed_roles)}"
            )
        if token != self._expected_token:
            self.denied.append(cmd)
            raise AccessDenied("invalid token")
        return self._subject.execute(cmd)


# ---------------------------------------------------------------------------
# Demo paths
# ---------------------------------------------------------------------------


def run_virtual_path() -> tuple[int, str, str, int, bool]:
    """
    VirtualProxy: no HeavyAgent until first execute; second call reuses it.

    Returns (init_before, result1, result2, init_after, same_real_instance).
    """
    HeavyAgent._reset_for_tests()
    proxy = VirtualProxy("scout")
    created_before = HeavyAgent.init_count
    first = proxy.execute("scan-alpha")
    second = proxy.execute("scan-beta")
    created_after = HeavyAgent.init_count
    same = proxy.real is not None and proxy.real.history == [
        "scan-alpha",
        "scan-beta",
    ]
    return created_before, first, second, created_after, same


def run_protection_path() -> tuple[str, str, str]:
    """
    ProtectionProxy: allow valid role+token; deny bad role; deny bad token.

    Returns (allowed_result, deny_role_msg, deny_token_msg).
    """
    HeavyAgent._reset_for_tests()
    real = HeavyAgent("worker")
    token = "mission-key"

    allowed_proxy = ProtectionProxy(
        real,
        allowed_roles=frozenset({"operator", "admin"}),
        expected_token=token,
        credentials=Credentials(role="operator", token=token),
    )
    allowed = allowed_proxy.execute("deploy")

    bad_role = ProtectionProxy(
        real,
        allowed_roles=frozenset({"admin"}),
        expected_token=token,
        credentials=Credentials(role="guest", token=token),
    )
    try:
        bad_role.execute("shutdown")
        deny_role = ""
    except AccessDenied as exc:
        deny_role = str(exc)

    bad_token = ProtectionProxy(
        real,
        allowed_roles=frozenset({"admin"}),
        expected_token=token,
        credentials=Credentials(role="admin", token="wrong"),
    )
    try:
        bad_token.execute("shutdown")
        deny_token = ""
    except AccessDenied as exc:
        deny_token = str(exc)

    return allowed, deny_role, deny_token


def main() -> None:
    print("Proxy demo · multi-agent RemoteAgent / HeavyAgent")
    print("Name wall: Proxy ≠ Decorator (access/lifecycle vs behavior stack)")
    print()

    print("=== 1) VirtualProxy: lazy create on first execute ===")
    before, r1, r2, after, same = run_virtual_path()
    print(f"  init_count before first execute: {before}")
    print(f"  first:  {r1}")
    print(f"  second: {r2}")
    print(f"  init_count after two executes:   {after}")
    print(f"  same real instance reused:       {same}")
    print("  → HeavyAgent constructed once, only when needed")

    print()
    print("=== 2) ProtectionProxy: role + token gate before forward ===")
    allowed, deny_role, deny_token = run_protection_path()
    print(f"  allowed:     {allowed}")
    print(f"  deny role:   {deny_role}")
    print(f"  deny token:  {deny_token}")
    print("  → same execute surface; access controlled, not re-decorated")
    print()
    print("OK: proxy demo (virtual + protection)")


if __name__ == "__main__":
    main()
