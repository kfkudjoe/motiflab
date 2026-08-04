"""Strategy demo — PathPlanner routing with interchangeable RouteStrategy."""

__version__ = "0.1.0"

__all__ = [
    "Edge",
    "Route",
    "RouteMap",
    "RouteStrategy",
    "ShortestHop",
    "SafestPath",
    "FuelEfficient",
    "PathPlanner",
    "main",
]

from .demo import (
    Edge,
    FuelEfficient,
    PathPlanner,
    Route,
    RouteMap,
    RouteStrategy,
    SafestPath,
    ShortestHop,
    main,
)
