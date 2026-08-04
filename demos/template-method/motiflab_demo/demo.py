"""
Template Method — mission run skeleton (fixed lifecycle, overridable steps).

Name wall: Template Method ≠ Strategy.
  - Template Method: inheritance — an abstract class owns the *invariant*
    algorithm skeleton (here ``run``); subclasses override primitive steps /
    hooks. Control flow lives in the base class (Hollywood: "don't call us,
    we'll call you").
  - Strategy: composition — the context holds a pluggable algorithm object
    and delegates the *whole* varying behaviour. Swap strategies at runtime
    without subclassing the context. Not the same GoF pattern.

Structure (GoF):
  AbstractClass   → MissionRun   (template: plan → equip → execute → debrief)
  ConcreteClasses → ReconMission, StrikeMission  (override step hooks)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List


# --- AbstractClass -----------------------------------------------------------


class MissionRun(ABC):
    """
    AbstractClass: fixed mission lifecycle; steps are overridable hooks.

    Subclasses do not reimplement ``run`` — they specialize plan / equip /
    execute / debrief. The skeleton is the invariant.
    """

    def __init__(self, objective: str) -> None:
        self.objective = objective
        self.log: List[str] = []

    def run(self) -> str:
        """
        Template method — invariant algorithm.

        plan → equip → execute → debrief. Only the step hooks vary.
        """
        self.plan()
        self.equip()
        result = self.execute()
        self.debrief(result)
        return result

    def plan(self) -> None:
        """Hook — default plan step; subclasses may override."""
        self.log.append(f"plan:{self.objective}")

    def equip(self) -> None:
        """Hook — default equip step; subclasses may override."""
        self.log.append("equip:standard")

    @abstractmethod
    def execute(self) -> str:
        """Primitive operation — must be specialized by concrete missions."""

    def debrief(self, result: str) -> None:
        """Hook — default debrief; subclasses may override."""
        self.log.append(f"debrief:{result}")


# --- ConcreteClasses ---------------------------------------------------------


class ReconMission(MissionRun):
    """ConcreteClass — sensor / scout package and reporting."""

    def equip(self) -> None:
        self.log.append("equip:optics+sigint")

    def execute(self) -> str:
        status = f"[recon] map complete for: {self.objective}"
        self.log.append("execute:recon")
        return status

    def debrief(self, result: str) -> None:
        self.log.append(f"debrief:intel-packet:{self.objective}")


class StrikeMission(MissionRun):
    """ConcreteClass — kinetic / effects package and BDA debrief."""

    def plan(self) -> None:
        self.log.append(f"plan:roe-check:{self.objective}")

    def equip(self) -> None:
        self.log.append("equip:ordnance+designator")

    def execute(self) -> str:
        status = f"[strike] effects applied on: {self.objective}"
        self.log.append("execute:strike")
        return status

    def debrief(self, result: str) -> None:
        self.log.append(f"debrief:bda:{self.objective}")


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Short instructional run of both concrete missions."""
    print("Template Method demo · mission run skeleton")
    print("Name wall: Template Method ≠ Strategy")
    print("  Template Method = inheritance skeleton (base owns control flow)")
    print("  Strategy        = composition algorithm (context holds strategy)")
    print()

    recon = ReconMission("grid-north ridge")
    strike = StrikeMission("relay node B7")

    for mission in (recon, strike):
        label = type(mission).__name__
        result = mission.run()
        print(f"{label}: {result}")
        print(f"  lifecycle: {' → '.join(mission.log)}")

    print()
    print("OK: template-method demo (skeleton · hooks · not Strategy)")


if __name__ == "__main__":
    main()
