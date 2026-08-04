"""pytest for proxy demo — VirtualProxy lifecycle + ProtectionProxy access."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    AccessDenied,
    Credentials,
    HeavyAgent,
    ProtectionProxy,
    VirtualProxy,
    main,
    run_protection_path,
    run_virtual_path,
)


@pytest.fixture(autouse=True)
def _reset_heavy_init_count():
    HeavyAgent._reset_for_tests()
    yield
    HeavyAgent._reset_for_tests()


def test_virtual_proxy_defers_init_until_first_execute():
    proxy = VirtualProxy("v-agent")
    assert proxy.real is None
    assert HeavyAgent.init_count == 0
    out = proxy.execute("ping")
    assert out == "v-agent:ok:ping"
    assert proxy.real is not None
    assert HeavyAgent.init_count == 1


def test_virtual_proxy_reuses_same_real_on_second_execute():
    proxy = VirtualProxy("v-agent")
    proxy.execute("one")
    real_first = proxy.real
    proxy.execute("two")
    assert proxy.real is real_first
    assert HeavyAgent.init_count == 1
    assert real_first is not None
    assert real_first.history == ["one", "two"]


def test_protection_allows_valid_role_and_token():
    real = HeavyAgent("guarded")
    proxy = ProtectionProxy(
        real,
        allowed_roles=frozenset({"operator", "admin"}),
        expected_token="secret-token",
        credentials=Credentials(role="operator", token="secret-token"),
    )
    assert proxy.execute("status") == "guarded:ok:status"
    assert real.history == ["status"]
    assert proxy.denied == []


def test_protection_denies_wrong_role():
    real = HeavyAgent("guarded")
    proxy = ProtectionProxy(
        real,
        allowed_roles=frozenset({"admin"}),
        expected_token="t",
        credentials=Credentials(role="guest", token="t"),
    )
    with pytest.raises(AccessDenied, match="role"):
        proxy.execute("nuke")
    assert real.history == []
    assert proxy.denied == ["nuke"]


def test_protection_denies_wrong_token():
    real = HeavyAgent("guarded")
    proxy = ProtectionProxy(
        real,
        allowed_roles=frozenset({"admin"}),
        expected_token="good",
        credentials=Credentials(role="admin", token="bad"),
    )
    with pytest.raises(AccessDenied, match="token"):
        proxy.execute("read")
    assert real.history == []
    assert proxy.denied == ["read"]


def test_run_virtual_path_lazy_then_reuse():
    created_before, first, second, created_after, same = run_virtual_path()
    assert created_before == 0
    assert first == "scout:ok:scan-alpha"
    assert second == "scout:ok:scan-beta"
    assert created_after == 1
    assert same is True


def test_run_protection_path_allow_and_deny():
    allowed, denied_role, denied_token = run_protection_path()
    assert allowed == "worker:ok:deploy"
    assert "role" in denied_role
    assert "token" in denied_token


def test_main_prints_both_proxies(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "VirtualProxy" in out
    assert "ProtectionProxy" in out
    assert "Proxy ≠ Decorator" in out or "Proxy != Decorator" in out
    assert "OK: proxy demo" in out
