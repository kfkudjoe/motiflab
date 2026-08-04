"""Adapter demo — C2 telemetry vendor → MissionSensor bridge."""

__all__ = [
    "MissionSensor",
    "NativeMissionSensor",
    "VendorTelemetryBox",
    "VendorSensorAdapter",
    "main",
]

from .demo import (
    MissionSensor,
    NativeMissionSensor,
    VendorSensorAdapter,
    VendorTelemetryBox,
    main,
)
