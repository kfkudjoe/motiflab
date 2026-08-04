"""Tests for Adapter demo — vendor mV API → MissionSensor.read() float."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

import pytest

from motiflab_demo.demo import (  # noqa: E402
    MissionSensor,
    NativeMissionSensor,
    VendorSensorAdapter,
    VendorTelemetryBox,
    main,
    poll_sensor,
)


def test_adapter_is_mission_sensor() -> None:
    box = VendorTelemetryBox(millivolts=1200.0)
    adapter = VendorSensorAdapter(box)
    assert isinstance(adapter, MissionSensor)


def test_read_converts_millivolts_to_volts() -> None:
    box = VendorTelemetryBox(millivolts=3300.0)
    adapter = VendorSensorAdapter(box)
    assert adapter.read() == pytest.approx(3.3)


def test_client_polls_native_and_adapted_uniformly() -> None:
    native = NativeMissionSensor(volts=1.25)
    adapted = VendorSensorAdapter(VendorTelemetryBox(millivolts=2500.0))
    assert poll_sensor(native) == pytest.approx(1.25)
    assert poll_sensor(adapted) == pytest.approx(2.5)


def test_adapter_reflects_adaptee_sample() -> None:
    """Object adapter delegates; changing vendor sample changes read()."""
    box = VendorTelemetryBox(millivolts=1000.0)
    adapter = VendorSensorAdapter(box)
    assert adapter.read() == pytest.approx(1.0)
    box._millivolts = 4500.0
    assert adapter.read() == pytest.approx(4.5)


def test_vendor_has_no_read_method() -> None:
    """Adaptee stays incompatible — client cannot call read() on vendor."""
    box = VendorTelemetryBox()
    assert not hasattr(box, "read")
    assert hasattr(box, "sample_millivolts")
    assert box.sample_millivolts() == pytest.approx(3300.0)


def test_main_prints_name_wall_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Adapter ≠ Facade" in out
    assert "native" in out
    assert "adapted" in out
    assert "OK: adapter demo" in out
