"""
Facade — multi-agent C2 recon via one MissionControl door.

Name wall: Facade ≠ Adapter
  - Facade: one simplified door into a *cluster of subsystems*. The client
    calls MissionControl.launch_recon(objective) and never wires Planner,
    CommsBus, or SensorNet. Ordering, hand-offs, and intermediate IDs stay
    inside the facade.
  - Adapter: converts one interface into another (compatibility / wrap an
    existing API). An adapter does not own multi-step coordination across
    several subsystems; it reshapes a single collaborator's surface.

Structure (GoF-style):
  Subsystems → Planner · CommsBus · SensorNet (stdlib stubs)
  Facade     → MissionControl.launch_recon(objective)
  Client     → main() / tests call only the facade door
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
from uuid import uuid4


# --- Subsystems (stdlib stubs; clients should not drive these directly) ------


class Planner:
    """Route planner: objective → ordered recon waypoints."""

    def draft_route(self, objective: str) -> Tuple[str, ...]:
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        slug = objective.strip().lower().replace(" ", "-")
        return (f"INGRESS-{slug}", f"OVERWATCH-{slug}", f"EGRESS-{slug}")


class CommsBus:
    """Mission comms: open a channel, transmit status payloads."""

    def open_channel(self, mission_id: str) -> str:
        if not mission_id or not mission_id.strip():
            raise ValueError("mission_id must be non-empty")
        return f"ch-{mission_id.strip()}"

    def transmit(self, channel: str, payload: str) -> str:
        if not channel or not channel.strip():
            raise ValueError("channel must be non-empty")
        return f"{channel}|{payload}"


class SensorNet:
    """Sensor grid: arm for an objective, then sample a reading."""

    def __init__(self) -> None:
        self._armed_for: Optional[str] = None

    def arm(self, objective: str) -> str:
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        self._armed_for = objective.strip()
        return f"armed:{self._armed_for}"

    def sample(self) -> str:
        if self._armed_for is None:
            raise RuntimeError("SensorNet.sample requires arm() first")
        return f"eo-ir@{self._armed_for}"


# --- Facade product ----------------------------------------------------------


@dataclass(frozen=True)
class ReconReport:
    """Immutable result of a facade-orchestrated recon launch."""

    mission_id: str
    objective: str
    waypoints: Tuple[str, ...]
    channel: str
    sensor_reading: str
    status_tx: str

    def summary(self) -> str:
        wp = " → ".join(self.waypoints)
        return (
            f"mission={self.mission_id} | objective={self.objective!r} | "
            f"route=[{wp}] | channel={self.channel} | "
            f"sensor={self.sensor_reading} | tx={self.status_tx}"
        )


# --- Facade ------------------------------------------------------------------


class MissionControl:
    """
    Facade: single door into Planner + CommsBus + SensorNet.

    Client code depends only on launch_recon(objective). Subsystem call order
    and intermediate identifiers never leak into the client.
    """

    def __init__(
        self,
        planner: Optional[Planner] = None,
        bus: Optional[CommsBus] = None,
        sensors: Optional[SensorNet] = None,
    ) -> None:
        # Optional injection keeps tests deterministic; production defaults
        # to owning the subsystem cluster behind the door.
        self._planner = planner if planner is not None else Planner()
        self._bus = bus if bus is not None else CommsBus()
        self._sensors = sensors if sensors is not None else SensorNet()

    def launch_recon(self, objective: str) -> ReconReport:
        """
        Coordinate recon: plan route → arm sensors → open channel →
        sample → transmit status. Client never touches subsystems.
        """
        if not objective or not objective.strip():
            raise ValueError("objective must be non-empty")
        objective = objective.strip()

        mission_id = f"recon-{uuid4().hex[:8]}"
        waypoints = self._planner.draft_route(objective)
        self._sensors.arm(objective)
        channel = self._bus.open_channel(mission_id)
        reading = self._sensors.sample()
        status_tx = self._bus.transmit(
            channel,
            f"RECON-OK:{objective}|sensors={reading}|wp={len(waypoints)}",
        )
        return ReconReport(
            mission_id=mission_id,
            objective=objective,
            waypoints=waypoints,
            channel=channel,
            sensor_reading=reading,
            status_tx=status_tx,
        )


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Client path: only MissionControl — never Planner/CommsBus/SensorNet."""
    print("Facade demo · multi-agent C2 recon")
    print("Name wall: Facade ≠ Adapter (one door into subsystem cluster)")
    print()

    mc = MissionControl()
    report = mc.launch_recon("grid-north ridge survey")
    print(f"report:  {report.summary()}")
    print()
    print("Client called MissionControl.launch_recon only.")
    print("Subsystems (Planner, CommsBus, SensorNet) stay behind the door.")
    print()
    print("OK: facade demo (orchestrator door)")


if __name__ == "__main__":
    main()
