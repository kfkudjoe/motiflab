"""
Command — multi-agent C2 ops as first-class request objects.

Name wall: Command ≠ bare callback.
  - Command: a request reified as an object with execute() and undo(). The
    invoker queues, runs, and reverses without knowing Move vs Arm details.
    History is a stack of Command objects — not ad-hoc reverse functions.
  - Bare callback: a naked callable (lambda / bound method) fired once. No
    uniform undo, no queue of polymorphic requests, no invoker history that
    treats every action the same way. Callbacks are fine for fire-and-forget;
    they are not the Command pattern.

Structure (GoF-style):
  Command   → protocol execute() -> str · undo() -> str
  Concrete  → MoveAgentCmd · ArmSensorCmd
  Receiver  → AgentPlatform (positions + sensor arm state)
  Invoker   → Invoker (queue pending · history stack · undo)
  Client    → main() / tests wire commands to receiver, drive invoker
"""

from __future__ import annotations

from typing import Dict, List, Optional, Protocol, runtime_checkable


# --- Command protocol --------------------------------------------------------


@runtime_checkable
class Command(Protocol):
    """Reified request: run forward and reverse through one surface."""

    def execute(self) -> str:
        """Apply the request; return a status line."""
        ...

    def undo(self) -> str:
        """Reverse the last successful execute; return a status line."""
        ...


# --- Receiver ----------------------------------------------------------------


class AgentPlatform:
    """
    C2 receiver: tracks agent grid positions and which sensors are armed.

    Commands call into this object; the invoker never mutates platform state
    directly. Coordinates are simple (x, y) grid cells.
    """

    def __init__(self) -> None:
        self._positions: Dict[str, tuple[int, int]] = {}
        self._armed: Dict[str, bool] = {}

    def place(self, agent_id: str, x: int, y: int) -> None:
        """Bootstrap an agent onto the grid (not a Command — setup only)."""
        aid = _require_id(agent_id, "agent_id")
        self._positions[aid] = (int(x), int(y))

    def position(self, agent_id: str) -> tuple[int, int]:
        aid = _require_id(agent_id, "agent_id")
        if aid not in self._positions:
            raise KeyError(f"unknown agent: {aid}")
        return self._positions[aid]

    def agents(self) -> tuple[str, ...]:
        return tuple(sorted(self._positions))

    def is_armed(self, sensor_id: str) -> bool:
        sid = _require_id(sensor_id, "sensor_id")
        return bool(self._armed.get(sid, False))

    def move_agent(self, agent_id: str, x: int, y: int) -> str:
        """Receiver op: set agent position. Used by MoveAgentCmd."""
        aid = _require_id(agent_id, "agent_id")
        if aid not in self._positions:
            raise KeyError(f"unknown agent: {aid}")
        self._positions[aid] = (int(x), int(y))
        return f"moved:{aid}@({x},{y})"

    def arm_sensor(self, sensor_id: str) -> str:
        """Receiver op: arm a sensor. Used by ArmSensorCmd."""
        sid = _require_id(sensor_id, "sensor_id")
        self._armed[sid] = True
        return f"armed:{sid}"

    def disarm_sensor(self, sensor_id: str) -> str:
        """Receiver op: disarm a sensor (undo path for ArmSensorCmd)."""
        sid = _require_id(sensor_id, "sensor_id")
        self._armed[sid] = False
        return f"disarmed:{sid}"


def _require_id(value: str, name: str) -> str:
    if not value or not str(value).strip():
        raise ValueError(f"{name} must be non-empty")
    return str(value).strip()


# --- Concrete commands -------------------------------------------------------


class MoveAgentCmd:
    """
    Move an agent to a target cell; undo restores the prior cell.

    Captures previous position on first execute so undo is self-contained.
    """

    def __init__(
        self,
        platform: AgentPlatform,
        agent_id: str,
        x: int,
        y: int,
    ) -> None:
        if platform is None:
            raise TypeError("platform required")
        self._platform = platform
        self._agent_id = _require_id(agent_id, "agent_id")
        self._x = int(x)
        self._y = int(y)
        self._prior: Optional[tuple[int, int]] = None
        self._done = False

    def execute(self) -> str:
        if self._done:
            raise RuntimeError("MoveAgentCmd already executed; undo first")
        self._prior = self._platform.position(self._agent_id)
        result = self._platform.move_agent(self._agent_id, self._x, self._y)
        self._done = True
        return result

    def undo(self) -> str:
        if not self._done or self._prior is None:
            raise RuntimeError("MoveAgentCmd nothing to undo")
        px, py = self._prior
        result = self._platform.move_agent(self._agent_id, px, py)
        self._prior = None
        self._done = False
        return f"undo:{result}"


class ArmSensorCmd:
    """
    Arm a sensor on the platform; undo disarms if this command armed it.

    If the sensor was already armed, execute is a no-op for state and undo
    leaves it armed (idempotent arm, faithful reverse).
    """

    def __init__(self, platform: AgentPlatform, sensor_id: str) -> None:
        if platform is None:
            raise TypeError("platform required")
        self._platform = platform
        self._sensor_id = _require_id(sensor_id, "sensor_id")
        self._was_armed: Optional[bool] = None
        self._done = False

    def execute(self) -> str:
        if self._done:
            raise RuntimeError("ArmSensorCmd already executed; undo first")
        self._was_armed = self._platform.is_armed(self._sensor_id)
        result = self._platform.arm_sensor(self._sensor_id)
        self._done = True
        return result

    def undo(self) -> str:
        if not self._done or self._was_armed is None:
            raise RuntimeError("ArmSensorCmd nothing to undo")
        if self._was_armed:
            # Already armed before execute — do not disarm on undo.
            self._done = False
            self._was_armed = None
            return f"undo:armed:{self._sensor_id} (unchanged)"
        result = self._platform.disarm_sensor(self._sensor_id)
        self._done = False
        self._was_armed = None
        return f"undo:{result}"


# --- Invoker (queue + history / undo) ----------------------------------------


class Invoker:
    """
    Holds a FIFO queue of pending Command objects and a LIFO undo history.

    - enqueue / flush: batch deferred execution (queue then run)
    - run: execute one command immediately and push history
    - undo: pop history and reverse the last completed command
    """

    def __init__(self) -> None:
        self._queue: List[Command] = []
        self._history: List[Command] = []

    def enqueue(self, cmd: Command) -> None:
        """Append a command to the pending queue (not yet executed)."""
        if cmd is None:
            raise TypeError("cmd required")
        self._queue.append(cmd)

    def pending(self) -> int:
        return len(self._queue)

    def history_depth(self) -> int:
        return len(self._history)

    def run(self, cmd: Command) -> str:
        """Execute immediately; push onto undo history."""
        if cmd is None:
            raise TypeError("cmd required")
        result = cmd.execute()
        self._history.append(cmd)
        return result

    def flush(self) -> List[str]:
        """Execute all queued commands in order; each lands on history."""
        results: List[str] = []
        while self._queue:
            cmd = self._queue.pop(0)
            results.append(self.run(cmd))
        return results

    def undo(self) -> str:
        """Reverse the most recently executed command (LIFO)."""
        if not self._history:
            raise RuntimeError("nothing to undo")
        cmd = self._history.pop()
        return cmd.undo()


# --- CLI ---------------------------------------------------------------------


def main() -> None:
    print("Command demo · multi-agent C2 ops as request objects")
    print("Name wall: Command ≠ bare callback")
    print()

    platform = AgentPlatform()
    platform.place("R1", 0, 0)
    platform.place("R2", 1, 1)

    inv = Invoker()

    # Queue a short op plan, then flush (queue → history).
    inv.enqueue(MoveAgentCmd(platform, "R1", 3, 4))
    inv.enqueue(ArmSensorCmd(platform, "EO-IR-1"))
    inv.enqueue(MoveAgentCmd(platform, "R2", 5, 0))
    print(f"queued: {inv.pending()}")
    for line in inv.flush():
        print(f"  flush → {line}")
    print(f"positions: R1={platform.position('R1')} R2={platform.position('R2')}")
    print(f"sensor EO-IR-1 armed: {platform.is_armed('EO-IR-1')}")
    print(f"history depth: {inv.history_depth()}")
    print()

    # Immediate run + stacked undos (LIFO reverse of plan).
    inv.run(MoveAgentCmd(platform, "R1", 9, 9))
    print(f"  run → R1 now {platform.position('R1')}")

    while inv.history_depth():
        line = inv.undo()
        print(f"  undo → {line}")

    print()
    print(f"final R1={platform.position('R1')} R2={platform.position('R2')}")
    print(f"final EO-IR-1 armed: {platform.is_armed('EO-IR-1')}")
    print()
    print("OK: command demo (queue · history · undo · not bare callbacks)")


if __name__ == "__main__":
    main()
