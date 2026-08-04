"""pytest for memento demo — MissionBoard / MissionMemento / Caretaker."""

from __future__ import annotations

import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

# Allow `pytest demos/memento/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    Caretaker,
    MissionBoard,
    MissionMemento,
    main,
    run_checkpoint_path,
)


def test_create_memento_captures_state() -> None:
    board = MissionBoard("obj-a", "plan", fuel=5)
    m = board.create_memento()
    assert isinstance(m, MissionMemento)
    assert m._payload() == ("obj-a", "plan", 5)


def test_restore_applies_snapshot() -> None:
    board = MissionBoard("obj-a", "plan", fuel=5)
    m = board.create_memento()
    board.objective = "changed"
    board.phase = "execute"
    board.fuel = 1
    board.restore(m)
    assert board.snapshot() == ("obj-a", "plan", 5)


def test_caretaker_save_restore_lifo() -> None:
    board = MissionBoard("mission", "plan", fuel=10)
    care = Caretaker(board)

    care.save()
    board.advance("execute", fuel_cost=2)
    care.save()
    board.advance("debrief", fuel_cost=1)
    board.objective = "mission-v2"

    assert board.snapshot() == ("mission-v2", "debrief", 7)
    assert care.depth() == 2

    care.restore()
    assert board.snapshot() == ("mission", "execute", 8)
    assert care.depth() == 1

    care.restore()
    assert board.snapshot() == ("mission", "plan", 10)
    assert care.depth() == 0


def test_caretaker_restore_empty_raises() -> None:
    board = MissionBoard("x", "plan", fuel=1)
    care = Caretaker(board)
    with pytest.raises(IndexError, match="no mementos"):
        care.restore()


def test_memento_is_frozen_caretaker_cannot_mutate_fields() -> None:
    """Encapsulation: caretaker (or any holder) cannot assign memento fields."""
    board = MissionBoard("obj", "plan", fuel=3)
    care = Caretaker(board)
    care.save()
    memento = care.peek()
    assert memento is not None

    with pytest.raises(FrozenInstanceError):
        memento._objective = "tampered"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        memento._phase = "hacked"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        memento._fuel = 0  # type: ignore[misc]

    # Snapshot still restores original state after failed mutations.
    board.objective = "live-changed"
    board.phase = "execute"
    board.fuel = 0
    care.restore()
    assert board.snapshot() == ("obj", "plan", 3)


def test_caretaker_does_not_rewrite_memento_via_public_api() -> None:
    """Caretaker surface is save/restore/depth/peek — no set_* on mementos."""
    care_methods = {n for n in dir(Caretaker) if not n.startswith("_")}
    assert "save" in care_methods
    assert "restore" in care_methods
    # No mutation helpers aimed at memento interiors.
    for forbidden in ("set_objective", "set_phase", "set_fuel", "mutate", "edit"):
        assert forbidden not in care_methods


def test_advance_consumes_fuel_and_changes_phase() -> None:
    board = MissionBoard("o", "plan", fuel=4)
    board.advance("execute", fuel_cost=2)
    assert board.phase == "execute"
    assert board.fuel == 2


def test_advance_insufficient_fuel_raises() -> None:
    board = MissionBoard("o", "plan", fuel=1)
    with pytest.raises(ValueError, match="insufficient fuel"):
        board.advance("execute", fuel_cost=5)


def test_board_rejects_invalid_construction() -> None:
    with pytest.raises(ValueError, match="objective"):
        MissionBoard("", "plan", 1)
    with pytest.raises(ValueError, match="phase"):
        MissionBoard("o", "  ", 1)
    with pytest.raises(ValueError, match="fuel"):
        MissionBoard("o", "plan", -1)


def test_restore_rejects_non_memento() -> None:
    board = MissionBoard("o", "plan", fuel=1)
    with pytest.raises(TypeError, match="MissionMemento"):
        board.restore(object())  # type: ignore[arg-type]


def test_run_checkpoint_path() -> None:
    after_mut, after_r1, after_r2, depth = run_checkpoint_path()
    assert after_mut == ("secure-relay+exfil", "debrief", 5)
    assert after_r1 == ("secure-relay", "execute", 7)
    assert after_r2 == ("secure-relay", "plan", 10)
    assert depth == 0


def test_main_prints_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Memento" in out
    assert "MissionBoard" in out
    assert "OK: memento demo" in out
    assert "FrozenInstanceError" in out
