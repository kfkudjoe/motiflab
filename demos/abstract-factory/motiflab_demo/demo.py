"""Abstract Factory demo — multi-agent runtime kit families.

# Name wall
# Abstract Factory = a *product family* (coherent suite of related products),
# not merely “a class with many factory methods.” The client depends only on
# abstract factory + abstract products; concrete families stay interchangeable
# as long as every product in a run comes from the same kit.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol


# --- abstract products -------------------------------------------------------


class Sensor(Protocol):
    family: str

    def read(self) -> str: ...


class Actuator(Protocol):
    family: str

    def drive(self, command: str) -> str: ...


class Bus(Protocol):
    family: str

    def publish(self, topic: str, payload: str) -> str: ...


# --- abstract factory --------------------------------------------------------


class AbstractAgentKit(ABC):
    """Creates a coherent triple: sensor + actuator + bus of one family."""

    @abstractmethod
    def make_sensor(self) -> Sensor: ...

    @abstractmethod
    def make_actuator(self) -> Actuator: ...

    @abstractmethod
    def make_bus(self) -> Bus: ...


# --- SimKit family (soft simulation) -----------------------------------------


@dataclass(frozen=True)
class SimSensor:
    family: str = "sim"

    def read(self) -> str:
        return "sim:sensor:noise=0.02"


@dataclass(frozen=True)
class SimActuator:
    family: str = "sim"

    def drive(self, command: str) -> str:
        return f"sim:actuator:applied={command}"


@dataclass(frozen=True)
class SimBus:
    family: str = "sim"

    def publish(self, topic: str, payload: str) -> str:
        return f"sim:bus:{topic}<-{payload}"


class SimKit(AbstractAgentKit):
    def make_sensor(self) -> Sensor:
        return SimSensor()

    def make_actuator(self) -> Actuator:
        return SimActuator()

    def make_bus(self) -> Bus:
        return SimBus()


# --- LiveKit family (hardware-facing stubs; stdlib strings only) -------------


@dataclass(frozen=True)
class LiveSensor:
    family: str = "live"

    def read(self) -> str:
        return "live:sensor:gpio/A0=0.71"


@dataclass(frozen=True)
class LiveActuator:
    family: str = "live"

    def drive(self, command: str) -> str:
        return f"live:actuator:pwm={command}"


@dataclass(frozen=True)
class LiveBus:
    family: str = "live"

    def publish(self, topic: str, payload: str) -> str:
        return f"live:bus:can0:{topic}<-{payload}"


class LiveKit(AbstractAgentKit):
    def make_sensor(self) -> Sensor:
        return LiveSensor()

    def make_actuator(self) -> Actuator:
        return LiveActuator()

    def make_bus(self) -> Bus:
        return LiveBus()


# --- client: orchestrator depends only on AbstractAgentKit -------------------


@dataclass(frozen=True)
class AgentRuntime:
    family: str
    sample: str
    action: str
    event: str


class Orchestrator:
    """Builds one coherent agent from whatever kit it is given."""

    def build(self, kit: AbstractAgentKit) -> AgentRuntime:
        sensor = kit.make_sensor()
        actuator = kit.make_actuator()
        bus = kit.make_bus()
        families = {sensor.family, actuator.family, bus.family}
        if len(families) != 1:
            raise ValueError(f"mixed product families: {sorted(families)}")
        family = next(iter(families))
        sample = sensor.read()
        action = actuator.drive("hold")
        event = bus.publish("telemetry", sample)
        return AgentRuntime(family=family, sample=sample, action=action, event=event)


def run_once(kit: AbstractAgentKit) -> AgentRuntime:
    return Orchestrator().build(kit)


def main() -> None:
    orch = Orchestrator()
    for label, kit in (("sim", SimKit()), ("live", LiveKit())):
        agent = orch.build(kit)
        print(f"{label}: family={agent.family}")
        print(f"  {agent.sample}")
        print(f"  {agent.action}")
        print(f"  {agent.event}")


if __name__ == "__main__":
    main()
