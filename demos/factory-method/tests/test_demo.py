"""Tests for Factory Method demo — product variance + creator hook."""

from __future__ import annotations

import sys
from pathlib import Path

# Host-runnable: demo package lives next to tests/, not on monorepo pythonpath.
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    ScoutAgent,
    ScoutMission,
    StrikeAgent,
    StrikeMission,
)


def test_scout_and_strike_products_differ():
    """Concrete creators must return different concrete products."""
    scout_agent = ScoutMission("obj-a").create_agent()
    strike_agent = StrikeMission("obj-b").create_agent()

    assert isinstance(scout_agent, ScoutAgent)
    assert isinstance(strike_agent, StrikeAgent)
    assert type(scout_agent) is not type(strike_agent)
    assert scout_agent.role != strike_agent.role
    assert scout_agent.role == "scout"
    assert strike_agent.role == "strike"


def test_creator_algorithm_invokes_factory_hook():
    """
    Creator lifecycle must call create_agent (the factory method) as part of
    the fixed plan → create_agent → deploy algorithm.
    """
    calls: list[str] = []

    class InstrumentedScout(ScoutMission):
        def create_agent(self):
            calls.append("create_agent")
            return super().create_agent()

        def plan(self) -> None:
            calls.append("plan")
            super().plan()

        def deploy(self, agent):
            calls.append("deploy")
            return super().deploy(agent)

    mission = InstrumentedScout("hook-check")
    result = mission.run()

    assert calls == ["plan", "create_agent", "deploy"]
    assert "scout" in result
    assert mission.log == [
        "plan:hook-check",
        "create:scout",
        "deploy:scout",
    ]


def test_run_produces_role_specific_status():
    scout_result = ScoutMission("alpha").run()
    strike_result = StrikeMission("beta").run()
    assert scout_result.startswith("[scout]")
    assert strike_result.startswith("[strike]")
    assert scout_result != strike_result
