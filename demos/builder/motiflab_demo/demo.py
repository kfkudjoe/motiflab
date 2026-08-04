"""
Builder — multi-agent C2 mission plan construction.

Name wall: Builder ≠ telescoping constructor.
  - Builder: stepwise setters on a mutable director/builder; build() seals an
    immutable product. Optional parameters stay optional; order of assembly is
    explicit; invalid intermediate states never leave the builder.
  - Telescoping ctor: one __init__ with many optional args (often None defaults).
    Combinatorial explosion of overloads / kwargs; hard to validate partial
    configs; no clear “seal” step.

Structure (GoF-style):
  Product   → MissionPlan (frozen)
  Builder   → MissionPlanBuilder (set_objective · add_waypoint ·
              with_sensor_suite · with_comms · build)
  Director  → optional recipes recon_recipe / strike_recipe
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple


# --- Product -----------------------------------------------------------------


@dataclass(frozen=True)
class MissionPlan:
    """
    Immutable product sealed by MissionPlanBuilder.build().

    No public mutators; construction only via the builder (or Director recipes).
    """

    objective: str
    waypoints: Tuple[str, ...]
    sensor_suite: str
    comms: str

    def summary(self) -> str:
        wp = " → ".join(self.waypoints) if self.waypoints else "(none)"
        return (
            f"objective={self.objective!r} | waypoints=[{wp}] | "
            f"sensors={self.sensor_suite} | comms={self.comms}"
        )


# --- Builder -----------------------------------------------------------------


class MissionPlanBuilder:
    """
    Stepwise construction of a MissionPlan.

    Call chain is fluent: each with_*/add_*/set_* returns self so callers can
    assemble a plan without a telescoping constructor. build() validates and
    returns a frozen MissionPlan; the builder may be reused after reset-on-build
    (fields cleared) so one builder instance can produce many plans.
    """

    def __init__(self) -> None:
        self._objective: Optional[str] = None
        self._waypoints: List[str] = []
        self._sensor_suite: Optional[str] = None
        self._comms: Optional[str] = None

    def set_objective(self, objective: str) -> MissionPlanBuilder:
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        self._objective = objective.strip()
        return self

    def add_waypoint(self, waypoint: str) -> MissionPlanBuilder:
        if not waypoint or not waypoint.strip():
            raise ValueError("waypoint must be non-empty")
        self._waypoints.append(waypoint.strip())
        return self

    def with_sensor_suite(self, suite: str) -> MissionPlanBuilder:
        if not suite or not suite.strip():
            raise ValueError("sensor_suite must be non-empty")
        self._sensor_suite = suite.strip()
        return self

    def with_comms(self, channel: str) -> MissionPlanBuilder:
        if not channel or not channel.strip():
            raise ValueError("comms must be non-empty")
        self._comms = channel.strip()
        return self

    def build(self) -> MissionPlan:
        """Seal an immutable MissionPlan; require objective + sensors + comms."""
        if self._objective is None:
            raise ValueError("build requires set_objective")
        if self._sensor_suite is None:
            raise ValueError("build requires with_sensor_suite")
        if self._comms is None:
            raise ValueError("build requires with_comms")
        plan = MissionPlan(
            objective=self._objective,
            waypoints=tuple(self._waypoints),
            sensor_suite=self._sensor_suite,
            comms=self._comms,
        )
        # Reset so the same builder can produce another plan cleanly.
        self._objective = None
        self._waypoints = []
        self._sensor_suite = None
        self._comms = None
        return plan


# --- Director (optional recipes) ---------------------------------------------


class Director:
    """
    Optional director: fixed recipes that drive MissionPlanBuilder steps.

    Recipes encode standard C2 packages so clients do not repeat the same
    step sequence; they still get an immutable MissionPlan from build().
    """

    def __init__(self, builder: Optional[MissionPlanBuilder] = None) -> None:
        self._builder = builder if builder is not None else MissionPlanBuilder()

    @property
    def builder(self) -> MissionPlanBuilder:
        return self._builder

    def recon_recipe(self, objective: str, waypoints: Sequence[str]) -> MissionPlan:
        """Recon package: EO/IR suite, low-signature mesh, ordered loiter points."""
        b = self._builder
        b.set_objective(objective)
        for wp in waypoints:
            b.add_waypoint(wp)
        b.with_sensor_suite("eo-ir+elint")
        b.with_comms("mesh-low-sig")
        return b.build()

    def strike_recipe(self, objective: str, waypoints: Sequence[str]) -> MissionPlan:
        """Strike package: targeting suite, priority burst link, ingress corridor."""
        b = self._builder
        b.set_objective(objective)
        for wp in waypoints:
            b.add_waypoint(wp)
        b.with_sensor_suite("targeting-lidar+ir")
        b.with_comms("burst-priority")
        return b.build()


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Print manual builder chain and both Director recipes."""
    print("Builder demo · multi-agent C2 MissionPlan")
    print("Name wall: Builder ≠ telescoping constructor")
    print()

    manual = (
        MissionPlanBuilder()
        .set_objective("grid-north ridge survey")
        .add_waypoint("RP-Alpha")
        .add_waypoint("LOITER-N2")
        .with_sensor_suite("eo-ir")
        .with_comms("uhf-relay")
        .build()
    )
    print(f"manual:  {manual.summary()}")

    director = Director()
    recon = director.recon_recipe(
        "relay node B7 recon",
        ("INGRESS-1", "OVERWATCH-B7", "EGRESS-S"),
    )
    strike = director.strike_recipe(
        "relay node B7 strike",
        ("IP-WEST", "RELEASE-B7"),
    )
    print(f"recon:   {recon.summary()}")
    print(f"strike:  {strike.summary()}")
    print()
    print("OK: builder demo (stepwise + director recipes)")


if __name__ == "__main__":
    main()
