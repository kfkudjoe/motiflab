"""Tests for Command · C2 execute/undo request objects (not bare callbacks)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/command/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    AgentPlatform,
    ArmSensorCmd,
    Command,
    Invoker,
    MoveAgentCmd,
    main,
)


@pytest.fixture
def platform() -> AgentPlatform:
    p = AgentPlatform()
    p.place("R1", 0, 0)
    p.place("R2", 2, 2)
    return p


def test_platform_place_and_position(platform: AgentPlatform) -> None:
    assert platform.position("R1") == (0, 0)
    assert "R1" in platform.agents()
    assert platform.is_armed("EO-1") is False


def test_platform_rejects_empty_ids() -> None:
    p = AgentPlatform()
    with pytest.raises(ValueError, match="agent_id"):
        p.place("  ", 0, 0)
    with pytest.raises(ValueError, match="sensor_id"):
        p.arm_sensor("")


def test_move_agent_cmd_execute_and_undo(platform: AgentPlatform) -> None:
    cmd: Command = MoveAgentCmd(platform, "R1", 4, 5)
    assert cmd.execute() == "moved:R1@(4,5)"
    assert platform.position("R1") == (4, 5)
    assert cmd.undo() == "undo:moved:R1@(0,0)"
    assert platform.position("R1") == (0, 0)


def test_move_rejects_double_execute_without_undo(platform: AgentPlatform) -> None:
    cmd = MoveAgentCmd(platform, "R1", 1, 1)
    cmd.execute()
    with pytest.raises(RuntimeError, match="already executed"):
        cmd.execute()


def test_move_undo_without_execute_fails(platform: AgentPlatform) -> None:
    cmd = MoveAgentCmd(platform, "R1", 1, 1)
    with pytest.raises(RuntimeError, match="nothing to undo"):
        cmd.undo()


def test_move_unknown_agent(platform: AgentPlatform) -> None:
    cmd = MoveAgentCmd(platform, "ghost", 0, 0)
    with pytest.raises(KeyError, match="unknown agent"):
        cmd.execute()


def test_arm_sensor_cmd_execute_and_undo(platform: AgentPlatform) -> None:
    cmd: Command = ArmSensorCmd(platform, "EO-IR-1")
    assert cmd.execute() == "armed:EO-IR-1"
    assert platform.is_armed("EO-IR-1") is True
    assert cmd.undo() == "undo:disarmed:EO-IR-1"
    assert platform.is_armed("EO-IR-1") is False


def test_arm_already_armed_undo_leaves_armed(platform: AgentPlatform) -> None:
    platform.arm_sensor("S1")
    cmd = ArmSensorCmd(platform, "S1")
    cmd.execute()
    assert platform.is_armed("S1") is True
    out = cmd.undo()
    assert "unchanged" in out
    assert platform.is_armed("S1") is True


def test_commands_satisfy_command_protocol(platform: AgentPlatform) -> None:
    move = MoveAgentCmd(platform, "R1", 1, 0)
    arm = ArmSensorCmd(platform, "S")
    assert isinstance(move, Command)
    assert isinstance(arm, Command)


def test_invoker_run_and_undo(platform: AgentPlatform) -> None:
    inv = Invoker()
    assert inv.run(MoveAgentCmd(platform, "R1", 8, 8)) == "moved:R1@(8,8)"
    assert platform.position("R1") == (8, 8)
    assert inv.history_depth() == 1
    assert inv.undo().startswith("undo:")
    assert platform.position("R1") == (0, 0)
    assert inv.history_depth() == 0


def test_invoker_undo_empty_raises() -> None:
    inv = Invoker()
    with pytest.raises(RuntimeError, match="nothing to undo"):
        inv.undo()


def test_invoker_queue_flush_fifo_then_lifo_undo(platform: AgentPlatform) -> None:
    inv = Invoker()
    inv.enqueue(MoveAgentCmd(platform, "R1", 1, 0))
    inv.enqueue(ArmSensorCmd(platform, "EO"))
    inv.enqueue(MoveAgentCmd(platform, "R2", 0, 9))
    assert inv.pending() == 3

    results = inv.flush()
    assert results == [
        "moved:R1@(1,0)",
        "armed:EO",
        "moved:R2@(0,9)",
    ]
    assert inv.pending() == 0
    assert inv.history_depth() == 3
    assert platform.position("R1") == (1, 0)
    assert platform.position("R2") == (0, 9)
    assert platform.is_armed("EO") is True

    # LIFO undo: last move R2, then disarm EO, then R1 home.
    assert inv.undo() == "undo:moved:R2@(2,2)"
    assert platform.position("R2") == (2, 2)
    assert inv.undo() == "undo:disarmed:EO"
    assert platform.is_armed("EO") is False
    assert inv.undo() == "undo:moved:R1@(0,0)"
    assert platform.position("R1") == (0, 0)
    assert inv.history_depth() == 0


def test_invoker_mixed_queue_and_immediate(platform: AgentPlatform) -> None:
    inv = Invoker()
    inv.enqueue(MoveAgentCmd(platform, "R1", 3, 3))
    inv.flush()
    inv.run(ArmSensorCmd(platform, "RADAR"))
    assert inv.history_depth() == 2
    inv.undo()
    assert platform.is_armed("RADAR") is False
    inv.undo()
    assert platform.position("R1") == (0, 0)


def test_command_not_bare_callback(platform: AgentPlatform) -> None:
    """
    Teaching point: Command is an object with execute + undo, not a naked fn.

    A bare callback has no undo, no invoker history protocol, no polymorphic
    queue of requests. We assert the object surface, not callability alone.
    """
    cmd = MoveAgentCmd(platform, "R1", 2, 2)
    assert callable(getattr(cmd, "execute"))
    assert callable(getattr(cmd, "undo"))
    # History holds Command objects, not bare callables.
    inv = Invoker()
    inv.run(cmd)
    assert inv.history_depth() == 1
    # Re-run path after undo works because state lives on the command object.
    inv.undo()
    inv.run(MoveAgentCmd(platform, "R1", 7, 7))
    assert platform.position("R1") == (7, 7)


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Command ≠ bare callback" in out
    assert "OK: command demo" in out
    assert "flush" in out
    assert "undo" in out
