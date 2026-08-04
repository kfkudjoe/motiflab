"""
Adapter — multi-agent C2 telemetry interface bridge.

Name wall: Adapter ≠ Facade.
  - Adapter: converts an *existing* foreign interface into the Target interface
    the client already depends on. One-to-one structural translation; the
    client code does not change.
  - Facade: offers a *simpler* entry point over a subsystem of many classes.
    It is about convenience/composition, not making an incompatible API look
    like a required Target. Adapter answers “wrong shape”; Facade answers
    “too many knobs.”

Structure (GoF object adapter):
  Target   → MissionSensor          (client expects read() -> float)
  Adaptee  → VendorTelemetryBox     (sample_millivolts() only)
  Adapter  → VendorSensorAdapter    (wraps adaptee; implements Target)
  Client   → poll_sensor / main     (depends only on MissionSensor)
"""

from __future__ import annotations

from abc import ABC, abstractmethod


# --- Target ------------------------------------------------------------------


class MissionSensor(ABC):
    """
    Target: the interface the C2 client already codes against.

    All sensors on the mission bus must expose read() -> float (engineering
    units, e.g. volts).
    """

    @abstractmethod
    def read(self) -> float:
        """Return the latest sample in client units (float)."""


class NativeMissionSensor(MissionSensor):
    """Concrete Target — already speaks MissionSensor; no adaptation needed."""

    def __init__(self, volts: float = 3.3) -> None:
        self._volts = float(volts)

    def read(self) -> float:
        return self._volts


# --- Adaptee (foreign vendor; cannot change) ---------------------------------


class VendorTelemetryBox:
    """
    Adaptee: third-party telemetry hardware API.

    Incompatible with MissionSensor — only sample_millivolts(), no read().
    Treated as sealed vendor code for this demo.
    """

    def __init__(self, millivolts: float = 3300.0) -> None:
        self._millivolts = float(millivolts)

    def sample_millivolts(self) -> float:
        """Vendor-only API: raw millivolt sample."""
        return self._millivolts


# --- Object Adapter ----------------------------------------------------------


class VendorSensorAdapter(MissionSensor):
    """
    Object Adapter: wraps a VendorTelemetryBox and presents MissionSensor.

    Composition (holds the adaptee) rather than class inheritance from the
    vendor type — the classic object-adapter form.
    """

    def __init__(self, vendor: VendorTelemetryBox) -> None:
        self._vendor = vendor

    def read(self) -> float:
        """Translate millivolts → volts so the client sees MissionSensor units."""
        return self._vendor.sample_millivolts() / 1000.0


# --- Client ------------------------------------------------------------------


def poll_sensor(sensor: MissionSensor) -> float:
    """Client code: depends only on MissionSensor.read() -> float."""
    return sensor.read()


# --- CLI entry ---------------------------------------------------------------


def main() -> None:
    """Short instructional run: native + adapted vendor on the same client."""
    print("Adapter demo · multi-agent C2 telemetry")
    print("Name wall: Adapter ≠ Facade")
    print()

    native = NativeMissionSensor(volts=5.0)
    vendor = VendorTelemetryBox(millivolts=3300.0)
    adapted = VendorSensorAdapter(vendor)

    native_v = poll_sensor(native)
    adapted_v = poll_sensor(adapted)

    print(f"native  MissionSensor.read() → {native_v:.3f} V")
    print(
        f"vendor  sample_millivolts()   → {vendor.sample_millivolts():.1f} mV"
    )
    print(f"adapted MissionSensor.read() → {adapted_v:.3f} V  (mV/1000)")
    print()
    print("OK: adapter demo (object adapter VendorTelemetryBox → MissionSensor)")


if __name__ == "__main__":
    main()
