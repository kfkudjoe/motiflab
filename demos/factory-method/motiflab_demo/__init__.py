"""Factory Method demo — multi-agent C2 mission dispatch."""

__all__ = [
    "Agent",
    "ScoutAgent",
    "StrikeAgent",
    "MissionDispatcher",
    "ScoutMission",
    "StrikeMission",
    "main",
]

from .demo import (
    Agent,
    MissionDispatcher,
    ScoutAgent,
    ScoutMission,
    StrikeAgent,
    StrikeMission,
    main,
)
