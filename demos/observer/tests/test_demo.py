"""pytest for observer demo — SensorFeed attach/detach/notify + boards."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    AlertBoard,
    LoggerBoard,
    Observer,
    SensorFeed,
    main,
    run_telemetry_path,
)


def test_attach_detach_notify_updates_logger() -> None:
    feed = SensorFeed("probe-a", value=1.0)
    logger = LoggerBoard("L")
    feed.attach(logger)
    feed.set_value(2.5)
    assert logger.lines == ["L:value=2.5"]
    feed.detach(logger)
    feed.set_value(9.0)
    assert logger.lines == ["L:value=2.5"]


def test_multiple_observers_receive_same_value() -> None:
    feed = SensorFeed("probe-b")
    a = LoggerBoard("A")
    b = LoggerBoard("B")
    feed.attach(a)
    feed.attach(b)
    feed.set_value(10.0)
    assert a.lines == ["A:value=10.0"]
    assert b.lines == ["B:value=10.0"]


def test_attach_is_idempotent() -> None:
    feed = SensorFeed("probe-c")
    logger = LoggerBoard("L")
    feed.attach(logger)
    feed.attach(logger)
    assert len(feed.observers) == 1
    feed.set_value(3.0)
    assert logger.lines == ["L:value=3.0"]


def test_alert_board_only_fires_above_threshold() -> None:
    feed = SensorFeed("probe-d")
    alert = AlertBoard(threshold=50.0, label="A")
    feed.attach(alert)
    feed.set_value(50.0)  # equal → no alert
    feed.set_value(49.9)  # below → no alert
    assert alert.alerts == []
    feed.set_value(50.1)
    assert alert.alerts == ["A:HIGH value=50.1 threshold=50.0"]


def test_notify_without_set_value_pushes_current() -> None:
    feed = SensorFeed("probe-e", value=7.0)
    logger = LoggerBoard("L")
    feed.attach(logger)
    feed.notify()
    assert logger.lines == ["L:value=7.0"]


def test_sensor_feed_rejects_empty_name() -> None:
    with pytest.raises(ValueError, match="name"):
        SensorFeed("")
    with pytest.raises(ValueError, match="name"):
        SensorFeed("   ")


def test_observer_is_abc() -> None:
    assert issubclass(LoggerBoard, Observer)
    assert issubclass(AlertBoard, Observer)
    with pytest.raises(TypeError):
        Observer()  # type: ignore[abstract]


def test_run_telemetry_path() -> None:
    logs, alerts, n_after_detach = run_telemetry_path()
    assert "logger:value=42.0" in logs
    assert "logger:value=91.5" in logs
    assert "logger:value=75.0" in logs
    assert any("value=99.0" in line for line in logs) is False
    assert any("91.5" in a for a in alerts)
    assert any("99.0" in a for a in alerts)
    assert n_after_detach == 1  # only AlertBoard remains


def test_main_prints_name_wall_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Observer ≠ Mediator" in out or "Observer != Mediator" in out
    assert "SensorFeed" in out or "sensor" in out.lower()
    assert "LoggerBoard" in out or "logger" in out.lower()
    assert "AlertBoard" in out or "alert" in out.lower()
    assert "OK: observer demo" in out
