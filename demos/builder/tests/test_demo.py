"""Tests for Builder demo — stepwise MissionPlan vs telescoping ctor."""

from __future__ import annotations

import sys
from pathlib import Path

# Host pytest runs from repo root; demo package is sibling of tests/.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from motiflab_demo.demo import Director, MissionPlan, MissionPlanBuilder, main


def test_stepwise_build_yields_immutable_plan() -> None:
    plan = (
        MissionPlanBuilder()
        .set_objective("obj-a")
        .add_waypoint("W1")
        .add_waypoint("W2")
        .with_sensor_suite("suite-x")
        .with_comms("link-y")
        .build()
    )
    assert isinstance(plan, MissionPlan)
    assert plan.objective == "obj-a"
    assert plan.waypoints == ("W1", "W2")
    assert plan.sensor_suite == "suite-x"
    assert plan.comms == "link-y"
    # frozen product — no field assignment
    with pytest.raises(Exception):
        plan.objective = "mutated"  # type: ignore[misc]


def test_build_requires_objective_sensors_comms() -> None:
    with pytest.raises(ValueError, match="set_objective"):
        MissionPlanBuilder().with_sensor_suite("s").with_comms("c").build()
    with pytest.raises(ValueError, match="with_sensor_suite"):
        MissionPlanBuilder().set_objective("o").with_comms("c").build()
    with pytest.raises(ValueError, match="with_comms"):
        MissionPlanBuilder().set_objective("o").with_sensor_suite("s").build()


def test_waypoints_optional_empty_tuple() -> None:
    plan = (
        MissionPlanBuilder()
        .set_objective("solo")
        .with_sensor_suite("basic")
        .with_comms("vhf")
        .build()
    )
    assert plan.waypoints == ()


def test_builder_resets_after_build() -> None:
    b = MissionPlanBuilder()
    first = (
        b.set_objective("one")
        .add_waypoint("A")
        .with_sensor_suite("s1")
        .with_comms("c1")
        .build()
    )
    second = (
        b.set_objective("two")
        .with_sensor_suite("s2")
        .with_comms("c2")
        .build()
    )
    assert first.objective == "one"
    assert first.waypoints == ("A",)
    assert second.objective == "two"
    assert second.waypoints == ()
    assert first is not second


def test_fluent_returns_same_builder() -> None:
    b = MissionPlanBuilder()
    assert b.set_objective("o") is b
    assert b.add_waypoint("w") is b
    assert b.with_sensor_suite("s") is b
    assert b.with_comms("c") is b


def test_director_recon_vs_strike_recipes_differ() -> None:
    d = Director()
    recon = d.recon_recipe("recon-obj", ("R1", "R2"))
    strike = d.strike_recipe("strike-obj", ("S1",))
    assert recon.objective == "recon-obj"
    assert strike.objective == "strike-obj"
    assert recon.waypoints == ("R1", "R2")
    assert strike.waypoints == ("S1",)
    # recipes fix different sensor/comms packages
    assert recon.sensor_suite != strike.sensor_suite
    assert recon.comms != strike.comms
    assert "eo-ir" in recon.sensor_suite or "elint" in recon.sensor_suite
    assert "targeting" in strike.sensor_suite
    assert recon.comms == "mesh-low-sig"
    assert strike.comms == "burst-priority"


def test_no_telescoping_ctor_on_product() -> None:
    """MissionPlan is sealed data only — construction path is the builder."""
    # Product can be constructed with all fields (dataclass), but the demo
    # surface for assembly is MissionPlanBuilder / Director, not optional kwargs soup.
    plan = MissionPlan(
        objective="direct",
        waypoints=("X",),
        sensor_suite="s",
        comms="c",
    )
    assert "direct" in plan.summary()
    # Builder is the supported stepwise path; signature has no optional-arg cascade.
    import inspect

    sig = inspect.signature(MissionPlanBuilder.__init__)
    # only self — no telescoping optional mission fields on the builder ctor
    assert list(sig.parameters) == ["self"]


def test_main_prints_manual_and_recipes(capsys: pytest.CaptureFixture[str]) -> None:
    main()
    out = capsys.readouterr().out
    assert "manual:" in out
    assert "recon:" in out
    assert "strike:" in out
    assert "OK: builder demo" in out
