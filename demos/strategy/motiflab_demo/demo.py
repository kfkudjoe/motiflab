"""
Strategy — multi-agent path planning (interchangeable routing algorithms).

Name wall: Strategy ≠ State.
  - Strategy: family of *algorithms* for the same problem (here: plan a route).
    The context (PathPlanner) holds a RouteStrategy and may *swap* it at
    runtime. Strategies are peers; selection is external (client/context),
    not driven by internal mode transitions.
  - State: object *mode* over its lifecycle. Behavior changes when the object
    enters another state; transitions are often owned by the states themselves.
    Primary force is “what mode am I in?”, not “which algorithm shall I run?”.

Structure (GoF):
  Strategy         → RouteStrategy.plan(start, goal, roadmap) -> Route
  ConcreteStrategy → ShortestHop, SafestPath, FuelEfficient
  Context          → PathPlanner (holds strategy; set_strategy for swap)
  Client           → main / plan_with (selects and swaps strategies)
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple


# --- Domain model ------------------------------------------------------------


@dataclass(frozen=True)
class Edge:
    """Directed link: destination node plus fuel cost and risk (higher = worse)."""

    to: str
    fuel: float
    risk: float

    def __post_init__(self) -> None:
        if self.fuel < 0:
            raise ValueError("fuel must be >= 0")
        if self.risk < 0:
            raise ValueError("risk must be >= 0")


@dataclass(frozen=True)
class Route:
    """Planned path with aggregate metrics used by demos/tests."""

    nodes: Tuple[str, ...]
    hops: int
    fuel: float
    risk: float
    strategy_name: str

    def __str__(self) -> str:
        path = " → ".join(self.nodes)
        return (
            f"{self.strategy_name}: {path} "
            f"(hops={self.hops}, fuel={self.fuel:g}, risk={self.risk:g})"
        )


class RouteMap:
    """
    Lightweight directed graph of named waypoints.

    Adjacency: node → list of Edge. Used as shared input to every strategy.
    """

    def __init__(self) -> None:
        self._adj: Dict[str, List[Edge]] = {}

    def add_edge(self, frm: str, to: str, *, fuel: float, risk: float) -> None:
        if not frm or not to:
            raise ValueError("node names must be non-empty")
        self._adj.setdefault(frm, []).append(Edge(to=to, fuel=fuel, risk=risk))
        self._adj.setdefault(to, [])  # ensure destination exists as a node

    def neighbors(self, node: str) -> Iterable[Edge]:
        return tuple(self._adj.get(node, ()))

    def nodes(self) -> Tuple[str, ...]:
        return tuple(sorted(self._adj.keys()))

    def has_node(self, node: str) -> bool:
        return node in self._adj


# --- Strategy ----------------------------------------------------------------


class RouteStrategy(ABC):
    """Strategy: compute a Route from start to goal on a RouteMap."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable label for logging / Route.strategy_name."""

    @abstractmethod
    def plan(self, start: str, goal: str, roadmap: RouteMap) -> Route:
        """Return a path from *start* to *goal*, or raise LookupError if none."""


def _require_endpoints(start: str, goal: str, roadmap: RouteMap) -> None:
    if not start or not goal:
        raise ValueError("start and goal must be non-empty")
    if not roadmap.has_node(start):
        raise LookupError(f"unknown start node: {start!r}")
    if not roadmap.has_node(goal):
        raise LookupError(f"unknown goal node: {goal!r}")


def _rebuild_route(
    prev: Dict[str, Optional[str]],
    edge_used: Dict[str, Edge],
    start: str,
    goal: str,
    strategy_name: str,
) -> Route:
    """Walk predecessor map into a Route with summed fuel/risk."""
    if goal not in prev and start != goal:
        raise LookupError(f"no path from {start!r} to {goal!r}")
    nodes: List[str] = []
    cur: Optional[str] = goal
    while cur is not None:
        nodes.append(cur)
        if cur == start:
            break
        cur = prev.get(cur)
    else:
        raise LookupError(f"no path from {start!r} to {goal!r}")
    nodes.reverse()
    if nodes[0] != start:
        raise LookupError(f"no path from {start!r} to {goal!r}")
    fuel = 0.0
    risk = 0.0
    for i in range(1, len(nodes)):
        edge = edge_used[nodes[i]]
        fuel += edge.fuel
        risk += edge.risk
    return Route(
        nodes=tuple(nodes),
        hops=len(nodes) - 1,
        fuel=fuel,
        risk=risk,
        strategy_name=strategy_name,
    )


class ShortestHop(RouteStrategy):
    """
    Minimize hop count (unweighted BFS).

    Ties broken by first-discovered path (stable adjacency order).
    """

    @property
    def name(self) -> str:
        return "ShortestHop"

    def plan(self, start: str, goal: str, roadmap: RouteMap) -> Route:
        _require_endpoints(start, goal, roadmap)
        if start == goal:
            return Route(
                nodes=(start,),
                hops=0,
                fuel=0.0,
                risk=0.0,
                strategy_name=self.name,
            )
        prev: Dict[str, Optional[str]] = {start: None}
        edge_used: Dict[str, Edge] = {}
        q: deque[str] = deque([start])
        while q:
            node = q.popleft()
            if node == goal:
                break
            for edge in roadmap.neighbors(node):
                if edge.to in prev:
                    continue
                prev[edge.to] = node
                edge_used[edge.to] = edge
                q.append(edge.to)
        return _rebuild_route(prev, edge_used, start, goal, self.name)


class SafestPath(RouteStrategy):
    """Minimize total risk along the path (Dijkstra on edge.risk)."""

    @property
    def name(self) -> str:
        return "SafestPath"

    def plan(self, start: str, goal: str, roadmap: RouteMap) -> Route:
        return _dijkstra(start, goal, roadmap, weight="risk", strategy_name=self.name)


class FuelEfficient(RouteStrategy):
    """Minimize total fuel along the path (Dijkstra on edge.fuel)."""

    @property
    def name(self) -> str:
        return "FuelEfficient"

    def plan(self, start: str, goal: str, roadmap: RouteMap) -> Route:
        return _dijkstra(start, goal, roadmap, weight="fuel", strategy_name=self.name)


def _dijkstra(
    start: str,
    goal: str,
    roadmap: RouteMap,
    *,
    weight: str,
    strategy_name: str,
) -> Route:
    """Dijkstra for weight in {'fuel', 'risk'}."""
    _require_endpoints(start, goal, roadmap)
    if start == goal:
        return Route(
            nodes=(start,),
            hops=0,
            fuel=0.0,
            risk=0.0,
            strategy_name=strategy_name,
        )
    if weight not in ("fuel", "risk"):
        raise ValueError("weight must be 'fuel' or 'risk'")

    dist: Dict[str, float] = {start: 0.0}
    prev: Dict[str, Optional[str]] = {start: None}
    edge_used: Dict[str, Edge] = {}
    heap: List[Tuple[float, str]] = [(0.0, start)]

    while heap:
        cost, node = heapq.heappop(heap)
        if cost != dist.get(node, float("inf")):
            continue
        if node == goal:
            break
        for edge in roadmap.neighbors(node):
            step = edge.fuel if weight == "fuel" else edge.risk
            nxt = cost + step
            if nxt < dist.get(edge.to, float("inf")):
                dist[edge.to] = nxt
                prev[edge.to] = node
                edge_used[edge.to] = edge
                heapq.heappush(heap, (nxt, edge.to))

    return _rebuild_route(prev, edge_used, start, goal, strategy_name)


# --- Context -----------------------------------------------------------------


class PathPlanner:
    """
    Context: holds a RouteStrategy and delegates plan() to it.

    Runtime swap via set_strategy — the teaching force of Strategy (peer
    algorithms chosen from outside, not internal state-machine transitions).
    """

    def __init__(self, strategy: RouteStrategy, roadmap: RouteMap) -> None:
        if strategy is None:
            raise TypeError("strategy required")
        if roadmap is None:
            raise TypeError("roadmap required")
        self._strategy = strategy
        self._roadmap = roadmap

    @property
    def strategy(self) -> RouteStrategy:
        return self._strategy

    @property
    def strategy_name(self) -> str:
        return self._strategy.name

    def set_strategy(self, strategy: RouteStrategy) -> None:
        """Swap the routing algorithm without rebuilding the planner."""
        if strategy is None:
            raise TypeError("strategy required")
        self._strategy = strategy

    def plan(self, start: str, goal: str) -> Route:
        return self._strategy.plan(start, goal, self._roadmap)


# --- Demo roadmap + helpers --------------------------------------------------


def demo_roadmap() -> RouteMap:
    """
    Fixed graph engineered so the three strategies disagree:

      Depot ──(fuel=4, risk=5)──► Site              # 1 hop  → ShortestHop
      Depot ──(1, 9)──► Beta ──(1, 9)──► Site       # fuel 2 → FuelEfficient
      Depot ──(3, 0)──► Gamma ──(3, 0)──► Delta
                            ──(3, 0)──► Site        # risk 0 → SafestPath

    Also a middling spur (Alpha) that is never optimal under any criterion.
    """
    m = RouteMap()
    # Direct: fewest hops, mediocre fuel/risk
    m.add_edge("Depot", "Site", fuel=4.0, risk=5.0)
    # Fuel-cheap but risky corridor
    m.add_edge("Depot", "Beta", fuel=1.0, risk=9.0)
    m.add_edge("Beta", "Site", fuel=1.0, risk=9.0)
    # Long safe corridor
    m.add_edge("Depot", "Gamma", fuel=3.0, risk=0.0)
    m.add_edge("Gamma", "Delta", fuel=3.0, risk=0.0)
    m.add_edge("Delta", "Site", fuel=3.0, risk=0.0)
    # Decoy: never wins hops / fuel / risk
    m.add_edge("Depot", "Alpha", fuel=3.0, risk=2.0)
    m.add_edge("Alpha", "Site", fuel=3.0, risk=2.0)
    return m


def plan_with(
    strategy: RouteStrategy,
    start: str = "Depot",
    goal: str = "Site",
    roadmap: Optional[RouteMap] = None,
) -> Route:
    """One-shot plan with a fresh PathPlanner (convenience for tests/main)."""
    planner = PathPlanner(strategy, roadmap if roadmap is not None else demo_roadmap())
    return planner.plan(start, goal)


def run_runtime_swap(
    start: str = "Depot",
    goal: str = "Site",
) -> Tuple[Route, Route, Route]:
    """
    Same PathPlanner instance; three strategies swapped at runtime.

    Returns (shortest, safest, fuel) routes in that order.
    """
    planner = PathPlanner(ShortestHop(), demo_roadmap())
    shortest = planner.plan(start, goal)
    planner.set_strategy(SafestPath())
    safest = planner.plan(start, goal)
    planner.set_strategy(FuelEfficient())
    fuel = planner.plan(start, goal)
    return shortest, safest, fuel


# --- CLI ---------------------------------------------------------------------


def main() -> None:
    print("Strategy demo · PathPlanner / RouteStrategy routing")
    print("Name wall: Strategy ≠ State (algorithm family vs object mode)")
    print()

    print("=== Runtime swap on one PathPlanner context ===")
    shortest, safest, fuel = run_runtime_swap()
    for label, route in (
        ("ShortestHop", shortest),
        ("SafestPath", safest),
        ("FuelEfficient", fuel),
    ):
        print(f"  {label:14} → {route}")

    print()
    print("  → same start/goal/map; only the strategy object changed")
    print("  → strategies are peer algorithms, not lifecycle modes (State)")
    print()
    print("OK: strategy demo (ShortestHop · SafestPath · FuelEfficient)")


if __name__ == "__main__":
    main()
