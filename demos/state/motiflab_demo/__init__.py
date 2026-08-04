"""State demo — AgentUnit lifecycle (Idle · EnRoute · Engaged · RTB)."""

__version__ = "0.1.0"

__all__ = [
    "AgentUnit",
    "Engaged",
    "EnRoute",
    "Idle",
    "IllegalTransition",
    "RTB",
    "UnitState",
    "main",
]

from .demo import (
    AgentUnit,
    Engaged,
    EnRoute,
    Idle,
    IllegalTransition,
    RTB,
    UnitState,
    main,
)
