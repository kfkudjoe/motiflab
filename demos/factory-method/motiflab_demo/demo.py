"""
Factory Method — multi-agent C2 mission dispatch.

Name wall: Factory Method ≠ Factory Principle.
  - Factory Method: one Creator lifecycle with a deferred *create* hook that
    subclasses override to return a concrete Product.
  - Factory Principle: broader "hide construction" idea (simple factory, DI,
    abstract factory, etc.). Not the same GoF pattern.

Structure (GoF):
  Creator        → MissionDispatcher   (plan → create_agent → deploy)
  ConcreteCreators → ScoutMission, StrikeMission
  Product        → Agent
  ConcreteProducts → ScoutAgent, StrikeAgent
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


# --- Product hierarchy -------------------------------------------------------


class Agent(ABC):
    """Product: an agent the mission can deploy."""

    role: str

    def describe(self) -> str:
        return f"{self.role} agent"

    @abstractmethod
    def execute(self, objective: str) -> str:
        """Carry out the mission objective; return a short status line."""


class ScoutAgent(Agent):
    """ConcreteProduct — recon / sensor package."""

    role = "scout"

    def execute(self, objective: str) -> str:
        return f"[scout] recon complete for: {objective}"


class StrikeAgent(Agent):
    """ConcreteProduct — kinetic / effect package."""

    role = "strike"

    def execute(self, objective: str) -> str:
        return f"[strike] effects applied on: {objective}"


# --- Creator hierarchy -------------------------------------------------------


class MissionDispatcher(ABC):
    """
    Creator: fixed mission lifecycle; factory method is create_agent().

    Subclasses do not reimplement plan/deploy — they only plug in the agent
    type via the create_agent hook.
    """

    def __init__(self, objective: str) -> None:
        self.objective = objective
        self.log: List[str] = []

    def plan(self) -> None:
        self.log.append(f"plan:{self.objective}")

    @abstractmethod
    def create_agent(self) -> Agent:
        """Factory method — override to choose the concrete Agent product."""

    def deploy(self, agent: Agent) -> str:
        status = agent.execute(self.objective)
        self.log.append(f"deploy:{agent.role}")
        return status

    def run(self) -> str:
        """
        Invariant algorithm: plan → create_agent → deploy.
        Only create_agent is specialized by subclasses.
        """
        self.plan()
        agent = self.create_agent()
        self.log.append(f"create:{agent.role}")
        return self.deploy(agent)


class ScoutMission(MissionDispatcher):
    """ConcreteCreator — produces ScoutAgent."""

    def create_agent(self) -> Agent:
        return ScoutAgent()


class StrikeMission(MissionDispatcher):
    """ConcreteCreator — produces StrikeAgent."""

    def create_agent(self) -> Agent:
        return StrikeAgent()


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Short instructional run of both concrete creators."""
    print("Factory Method demo · multi-agent C2")
    print("Name wall: Factory Method ≠ Factory Principle")
    print()

    scout = ScoutMission("grid-north ridge")
    strike = StrikeMission("relay node B7")

    for mission in (scout, strike):
        label = type(mission).__name__
        result = mission.run()
        print(f"{label}: {result}")
        print(f"  lifecycle: {' → '.join(mission.log)}")


if __name__ == "__main__":
    main()
