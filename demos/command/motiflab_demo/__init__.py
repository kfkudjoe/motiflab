"""Command demo — C2 ops as first-class execute/undo objects (GoF Command)."""

__version__ = "0.1.0"

from .demo import (
    AgentPlatform,
    ArmSensorCmd,
    Command,
    Invoker,
    MoveAgentCmd,
    main,
)

__all__ = [
    "AgentPlatform",
    "ArmSensorCmd",
    "Command",
    "Invoker",
    "MoveAgentCmd",
    "main",
]
