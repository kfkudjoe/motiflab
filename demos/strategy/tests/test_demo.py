"""pytest for strategy demo — PathPlanner + RouteStrategy runtime swap."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    Edge,
    FuelEfficient,
    PathPlanner,
    Route,
    RouteMap,
    RouteStrategy,
    SafestPath,
    ShortestHop,
    demo_roadmap,
    main,
    plan_with,
    run_runtime_swap,
)


# --- Domain graph ------------------------------------------------------------


def test_demo_roadmap_has_expected_nodes() -> None:
    m = demo_roadmap()
    for n in ("Depot", "Site", "Beta", "Gamma", "Delta", "Alpha"):
        assert m.has_node(n)


def test_edge_rejects_negative_metrics() -> None:
    with pytest.raises(ValueError, match="fuel"):
        Edge(to="X", fuel=-1.0, risk=0.0)
    with pytest.raises(ValueError, match="risk"):
        Edge(to="X", fuel=0.0, risk=-0.1)


def test_add_edge_rejects_empty_names() -> None:
    m = RouteMap()
    with pytest.raises(ValueError, match="non-empty"):
        m.add_edge("", "B", fuel=1.0, risk=0.0)


# --- Concrete strategies on the demo map -------------------------------------


def test_shortest_hop_picks_direct_depot_site() -> None:
    r = plan_with(ShortestHop())
    assert r.nodes == ("Depot", "Site")
    assert r.hops == 1
    assert r.strategy_name == "ShortestHop"
    assert r.fuel == pytest.approx(4.0)
    assert r.risk == pytest.approx(5.0)


def test_safest_path_picks_zero_risk_corridor() -> None:
    r = plan_with(SafestPath())
    assert r.nodes == ("Depot", "Gamma", "Delta", "Site")
    assert r.hops == 3
    assert r.risk == pytest.approx(0.0)
    assert r.fuel == pytest.approx(9.0)
    assert r.strategy_name == "SafestPath"


def test_fuel_efficient_picks_beta_corridor() -> None:
    r = plan_with(FuelEfficient())
    assert r.nodes == ("Depot", "Beta", "Site")
    assert r.hops == 2
    assert r.fuel == pytest.approx(2.0)
    assert r.risk == pytest.approx(18.0)
    assert r.strategy_name == "FuelEfficient"


def test_three_strategies_disagree_on_demo_map() -> None:
    a = plan_with(ShortestHop()).nodes
    b = plan_with(SafestPath()).nodes
    c = plan_with(FuelEfficient()).nodes
    assert len({a, b, c}) == 3


def test_strategies_are_route_strategy() -> None:
    for s in (ShortestHop(), SafestPath(), FuelEfficient()):
        assert isinstance(s, RouteStrategy)


# --- Context: PathPlanner + runtime swap -------------------------------------


def test_path_planner_delegates_to_current_strategy() -> None:
    planner = PathPlanner(ShortestHop(), demo_roadmap())
    assert planner.strategy_name == "ShortestHop"
    r = planner.plan("Depot", "Site")
    assert r.nodes == ("Depot", "Site")


def test_set_strategy_runtime_swap_changes_result() -> None:
    planner = PathPlanner(ShortestHop(), demo_roadmap())
    first = planner.plan("Depot", "Site")
    planner.set_strategy(FuelEfficient())
    assert planner.strategy_name == "FuelEfficient"
    second = planner.plan("Depot", "Site")
    assert first.nodes != second.nodes
    assert second.nodes == ("Depot", "Beta", "Site")
    planner.set_strategy(SafestPath())
    third = planner.plan("Depot", "Site")
    assert third.nodes == ("Depot", "Gamma", "Delta", "Site")


def test_run_runtime_swap_returns_three_distinct_routes() -> None:
    shortest, safest, fuel = run_runtime_swap()
    assert shortest.strategy_name == "ShortestHop"
    assert safest.strategy_name == "SafestPath"
    assert fuel.strategy_name == "FuelEfficient"
    assert shortest.nodes != safest.nodes != fuel.nodes
    assert shortest.nodes != fuel.nodes


def test_planner_rejects_none_strategy() -> None:
    with pytest.raises(TypeError, match="strategy"):
        PathPlanner(None, demo_roadmap())  # type: ignore[arg-type]
    planner = PathPlanner(ShortestHop(), demo_roadmap())
    with pytest.raises(TypeError, match="strategy"):
        planner.set_strategy(None)  # type: ignore[arg-type]


# --- Edge cases --------------------------------------------------------------


def test_start_equals_goal_zero_length_route() -> None:
    r = plan_with(ShortestHop(), start="Depot", goal="Depot")
    assert r.nodes == ("Depot",)
    assert r.hops == 0
    assert r.fuel == 0.0
    assert r.risk == 0.0


def test_unknown_node_raises_lookup() -> None:
    with pytest.raises(LookupError, match="unknown start"):
        plan_with(ShortestHop(), start="Nowhere", goal="Site")
    with pytest.raises(LookupError, match="unknown goal"):
        plan_with(ShortestHop(), start="Depot", goal="Nowhere")


def test_no_path_raises_lookup() -> None:
    m = RouteMap()
    m.add_edge("A", "B", fuel=1.0, risk=1.0)
    # C is isolated (only present as unused — add as dead node via edge target)
    m.add_edge("X", "Y", fuel=1.0, risk=1.0)
    planner = PathPlanner(ShortestHop(), m)
    with pytest.raises(LookupError, match="no path"):
        planner.plan("A", "Y")


def test_route_str_includes_strategy_and_metrics() -> None:
    r = Route(
        nodes=("A", "B"),
        hops=1,
        fuel=2.5,
        risk=1.0,
        strategy_name="ShortestHop",
    )
    s = str(r)
    assert "ShortestHop" in s
    assert "A → B" in s
    assert "hops=1" in s


# --- main --------------------------------------------------------------------


def test_main_prints_name_wall_and_ok(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "Strategy ≠ State" in out or "Strategy != State" in out
    assert "ShortestHop" in out
    assert "SafestPath" in out
    assert "FuelEfficient" in out
    assert "OK: strategy demo" in out
    # Distinct paths should appear in CLI output
    assert "Depot → Site" in out
    assert "Beta" in out
    assert "Gamma" in out

