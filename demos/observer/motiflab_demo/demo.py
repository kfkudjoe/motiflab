"""
Observer — telemetry subject notifies attached boards on value change.

Name wall: Observer ≠ Mediator.
  - Observer: one Subject holds state; dependents (Observers) attach and are
    pushed updates via notify(). Coupling is subject→observer only for the
    change broadcast; observers do not route messages among themselves.
  - Mediator: colleagues talk *through a hub* so peers stay decoupled from
    each other. The hub owns interaction policy. That is not "subject pushes
    state to N listeners" — it is multi-party coordination via a middleman.

Structure (GoF-style):
  Subject   → SensorFeed.attach / detach / notify · set_value triggers notify
  Observer  → LoggerBoard, AlertBoard (update on each value change)
  Client    → main() / tests wire feed + boards
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Sequence


# ---------------------------------------------------------------------------
# Observer
# ---------------------------------------------------------------------------


class Observer(ABC):
    """Dependent that reacts when the subject's value changes."""

    @abstractmethod
    def update(self, value: float) -> None:
        """Receive the subject's latest value after a change."""


# ---------------------------------------------------------------------------
# Subject — SensorFeed (telemetry)
# ---------------------------------------------------------------------------


class SensorFeed:
    """
    Concrete subject: a named telemetry stream.

    attach / detach manage the observer list; set_value updates state and
    notify() pushes the new reading to every attached observer. Observers
    are independent — none of them coordinate the others (that would lean
    Mediator).
    """

    def __init__(self, name: str, *, value: float = 0.0) -> None:
        if not name or not name.strip():
            raise ValueError("name must be non-empty")
        self._name = name.strip()
        self._value = float(value)
        self._observers: List[Observer] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def value(self) -> float:
        return self._value

    @property
    def observers(self) -> Sequence[Observer]:
        """Snapshot of attached observers (read-only view for tests/CLI)."""
        return tuple(self._observers)

    def attach(self, observer: Observer) -> None:
        if observer is None:
            raise TypeError("observer required")
        if observer in self._observers:
            return
        self._observers.append(observer)

    def detach(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self) -> None:
        """Push current value to every attached observer."""
        current = self._value
        for obs in list(self._observers):
            obs.update(current)

    def set_value(self, value: float) -> None:
        """Change reading and notify observers (even if value is unchanged)."""
        self._value = float(value)
        self.notify()


# ---------------------------------------------------------------------------
# Concrete observers
# ---------------------------------------------------------------------------


class LoggerBoard(Observer):
    """
    Records every update as a log line. *lines* is injectable so tests and
    main() can inspect the trail without I/O.
    """

    def __init__(
        self,
        label: str = "logger",
        *,
        lines: Optional[List[str]] = None,
    ) -> None:
        self.label = label
        self.lines: List[str] = lines if lines is not None else []

    def update(self, value: float) -> None:
        self.lines.append(f"{self.label}:value={value}")


class AlertBoard(Observer):
    """
    Emits an alert when *value* is strictly above *threshold*.

    Below/at threshold: silent (no alert line). Above: records a high reading.
    """

    def __init__(
        self,
        threshold: float,
        *,
        label: str = "alert",
        alerts: Optional[List[str]] = None,
    ) -> None:
        self.threshold = float(threshold)
        self.label = label
        self.alerts: List[str] = alerts if alerts is not None else []

    def update(self, value: float) -> None:
        if value > self.threshold:
            self.alerts.append(
                f"{self.label}:HIGH value={value} threshold={self.threshold}"
            )


# ---------------------------------------------------------------------------
# Demo path
# ---------------------------------------------------------------------------


def run_telemetry_path() -> tuple[List[str], List[str], int]:
    """
    SensorFeed with LoggerBoard + AlertBoard; value changes and one detach.

    Returns (log_lines, alert_lines, observers_after_detach).
    Logger lines exclude the post-detach 99.0 reading; alerts include it.
    """
    feed = SensorFeed("reactor-core-temp", value=20.0)
    logger = LoggerBoard("logger")
    alerter = AlertBoard(threshold=80.0, label="alert")

    feed.attach(logger)
    feed.attach(alerter)

    feed.set_value(42.0)  # log only
    feed.set_value(91.5)  # log + alert
    feed.set_value(75.0)  # log only

    # Detach logger: further updates reach alert only.
    feed.detach(logger)
    feed.set_value(99.0)  # alert only

    return list(logger.lines), list(alerter.alerts), len(feed.observers)


def main() -> None:
    print("Observer demo · SensorFeed telemetry → LoggerBoard / AlertBoard")
    print("Name wall: Observer ≠ Mediator (broadcast state vs hub-routed peers)")
    print()

    feed = SensorFeed("reactor-core-temp", value=20.0)
    logger = LoggerBoard("logger")
    alerter = AlertBoard(threshold=80.0, label="alert")

    feed.attach(logger)
    feed.attach(alerter)
    print(f"  subject: {feed.name} initial={feed.value}")
    print(f"  attached: {len(feed.observers)} observers")
    print()

    samples = [42.0, 91.5, 75.0]
    for v in samples:
        feed.set_value(v)
        print(f"  set_value({v}) → notified {len(feed.observers)} boards")

    print()
    print("logger lines:")
    for line in logger.lines:
        print(f"  {line}")
    print("alerts:")
    for line in alerter.alerts:
        print(f"  {line}")

    print()
    feed.detach(logger)
    feed.set_value(99.0)
    print(f"  after detach(logger), set_value(99.0): logger still has {len(logger.lines)} lines")
    print(f"  alerts now: {alerter.alerts}")
    print("  → subject pushes to attached list only; boards never route each other")
    print()
    print("OK: observer demo (attach/detach/notify · value change)")


if __name__ == "__main__":
    main()
