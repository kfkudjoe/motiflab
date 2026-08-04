"""
Memento — MissionBoard checkpoints (objective, phase, fuel).

Roles (GoF-style):
  Originator → MissionBoard  — owns mutable state; alone creates/restores
  Memento    → MissionMemento — opaque, immutable snapshot of that state
  Caretaker  → Caretaker      — stack of save/restore; never mutates snapshot fields

Encapsulation force: Caretaker holds mementos but has no write path into them.
  frozen + private fields = narrow interface; only MissionBoard.restore() reads.

Name wall: Memento ≠ Command.
  - Memento: capture/restore *state* without exposing internals.
  - Command: encapsulate a *request* (do/undo operations), not a state blob.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Memento — opaque immutable snapshot (narrow interface to caretakers)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MissionMemento:
    """
    Opaque checkpoint of a MissionBoard.

    Leading-underscore fields are not part of the caretaker surface.
    frozen=True: assignment to any field raises dataclasses.FrozenInstanceError.
    Only MissionBoard.restore() is entitled to read via _payload().
    """

    _objective: str
    _phase: str
    _fuel: int

    def _payload(self) -> Tuple[str, str, int]:
        """Originator-only unwrap. Caretakers must not call this."""
        return self._objective, self._phase, self._fuel


# ---------------------------------------------------------------------------
# Originator — MissionBoard
# ---------------------------------------------------------------------------


class MissionBoard:
    """
    Originator: live mission state (objective, phase, fuel).

    create_memento() freezes a snapshot; restore() applies one.
    External code may mutate the board; only mementos travel through Caretaker.
    """

    def __init__(self, objective: str, phase: str, fuel: int) -> None:
        if not objective or not objective.strip():
            raise ValueError("objective required")
        if not phase or not phase.strip():
            raise ValueError("phase required")
        if fuel < 0:
            raise ValueError("fuel must be >= 0")
        self.objective = objective.strip()
        self.phase = phase.strip()
        self.fuel = fuel

    def snapshot(self) -> Tuple[str, str, int]:
        """Current live state as a plain tuple (for tests / display)."""
        return self.objective, self.phase, self.fuel

    def create_memento(self) -> MissionMemento:
        """Capture opaque snapshot of current state."""
        return MissionMemento(
            _objective=self.objective,
            _phase=self.phase,
            _fuel=self.fuel,
        )

    def restore(self, memento: MissionMemento) -> None:
        """Apply a snapshot produced by create_memento (or equivalent)."""
        if not isinstance(memento, MissionMemento):
            raise TypeError("memento must be MissionMemento")
        objective, phase, fuel = memento._payload()
        self.objective = objective
        self.phase = phase
        self.fuel = fuel

    def advance(self, phase: str, *, fuel_cost: int = 1) -> None:
        """Mutate live state (simulates mission progress that we may undo)."""
        if fuel_cost < 0:
            raise ValueError("fuel_cost must be >= 0")
        if self.fuel < fuel_cost:
            raise ValueError("insufficient fuel")
        if not phase or not phase.strip():
            raise ValueError("phase required")
        self.phase = phase.strip()
        self.fuel -= fuel_cost


# ---------------------------------------------------------------------------
# Caretaker — stack save / restore (no memento field mutation)
# ---------------------------------------------------------------------------


class Caretaker:
    """
    Holds a LIFO stack of MissionMemento instances.

    save()  — ask originator for a memento and push
    restore() — pop and hand back to originator; never open or rewrite fields
    """

    def __init__(self, board: MissionBoard) -> None:
        self._board = board
        self._stack: List[MissionMemento] = []

    def depth(self) -> int:
        return len(self._stack)

    def save(self) -> None:
        """Push an opaque snapshot of the current board."""
        self._stack.append(self._board.create_memento())

    def restore(self) -> None:
        """Pop last snapshot and apply it to the board."""
        if not self._stack:
            raise IndexError("no mementos to restore")
        memento = self._stack.pop()
        self._board.restore(memento)

    def peek(self) -> MissionMemento | None:
        """Top memento reference without restore (still opaque)."""
        if not self._stack:
            return None
        return self._stack[-1]


# ---------------------------------------------------------------------------
# Demo path
# ---------------------------------------------------------------------------


def run_checkpoint_path() -> Tuple[
    Tuple[str, str, int],
    Tuple[str, str, int],
    Tuple[str, str, int],
    int,
]:
    """
    Save → mutate twice → restore once → restore again.

    Returns (state_after_mutates, state_after_first_restore,
             state_after_second_restore, final_stack_depth).
    """
    board = MissionBoard("secure-relay", "plan", fuel=10)
    care = Caretaker(board)

    care.save()  # checkpoint A: plan / 10
    board.advance("execute", fuel_cost=3)
    care.save()  # checkpoint B: execute / 7
    board.advance("debrief", fuel_cost=2)
    board.objective = "secure-relay+exfil"

    after_mutates = board.snapshot()
    care.restore()  # back to B
    after_first = board.snapshot()
    care.restore()  # back to A
    after_second = board.snapshot()
    return after_mutates, after_first, after_second, care.depth()


def main() -> None:
    print("Memento demo · MissionBoard originator / opaque MissionMemento")
    print("Name wall: Memento ≠ Command (state snapshot vs request object)")
    print()

    board = MissionBoard("secure-relay", "plan", fuel=10)
    care = Caretaker(board)
    print(f"  start:  {board.snapshot()}")

    care.save()
    board.advance("execute", fuel_cost=3)
    print(f"  after advance→execute: {board.snapshot()}  stack={care.depth()}")

    care.save()
    board.advance("debrief", fuel_cost=2)
    board.objective = "secure-relay+exfil"
    print(f"  after debrief+reobj:    {board.snapshot()}  stack={care.depth()}")

    care.restore()
    print(f"  restore #1 (→ execute): {board.snapshot()}  stack={care.depth()}")
    care.restore()
    print(f"  restore #2 (→ plan):    {board.snapshot()}  stack={care.depth()}")

    # Encapsulation check for the narrative: frozen memento rejects field writes.
    snap = board.create_memento()
    try:
        snap._fuel = 999  # type: ignore[misc]
        frozen_ok = False
    except Exception as exc:  # FrozenInstanceError
        frozen_ok = type(exc).__name__ == "FrozenInstanceError"
    print(f"  memento field write blocked (FrozenInstanceError): {frozen_ok}")
    print()
    print("OK: memento demo (save/restore stack · opaque snapshot)")


if __name__ == "__main__":
    main()
