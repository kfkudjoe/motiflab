"""Chain of Responsibility demo — C2 alert escalation chain."""

from .demo import (
    Alert,
    CommandPost,
    Handler,
    LocalWatch,
    SectorOps,
    Severity,
    build_chain,
    main,
)

__all__ = [
    "Alert",
    "CommandPost",
    "Handler",
    "LocalWatch",
    "SectorOps",
    "Severity",
    "build_chain",
    "main",
]
