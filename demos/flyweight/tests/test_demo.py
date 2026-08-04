"""Tests for Flyweight · sim map tiles (TerrainType factory cache)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow `pytest demos/flyweight/tests` from monorepo root (no extra pytest.ini).
_DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(_DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(_DEMO_ROOT))

from motiflab_demo.demo import (  # noqa: E402
    MapCell,
    TerrainFactory,
    TerrainType,
    build_sample_map,
    default_factory,
    main,
)


def test_default_factory_caches_stock_terrains() -> None:
    factory = default_factory()
    assert factory.cached_names() == ["grass", "mountain", "road", "water"]
    assert factory.cache_size() == 4
    grass = factory.get_terrain("grass")
    assert grass.name == "grass"
    assert grass.movement_cost == 1
    assert grass.glyph == "."
    water = factory.get_terrain("water")
    assert water.movement_cost == 3
    assert water.glyph == "~"


def test_factory_returns_same_instance_for_same_name() -> None:
    factory = TerrainFactory()
    a = factory.get_terrain("swamp", movement_cost=4, glyph="s")
    b = factory.get_terrain("swamp")
    c = factory.get_terrain("swamp", movement_cost=99, glyph="Z")
    assert a is b is c
    assert factory.cache_size() == 1
    # first definition wins on cache hit
    assert c.movement_cost == 4
    assert c.glyph == "s"


def test_different_names_are_distinct_flyweights() -> None:
    factory = default_factory()
    grass = factory.get_terrain("grass")
    road = factory.get_terrain("road")
    assert grass is not road
    assert grass.glyph != road.glyph
    assert factory.cache_size() == 4


def test_map_cells_share_terrain_identity() -> None:
    factory = default_factory()
    cells = build_sample_map(factory)
    assert len(cells) == 12
    grass = [c for c in cells if c.terrain.name == "grass"]
    assert len(grass) >= 2
    shared = grass[0].terrain
    assert all(c.terrain is shared for c in grass)
    # many cells, few flyweights
    assert factory.cache_size() < len(cells)
    assert factory.cache_size() == 4


def test_extrinsic_coords_are_per_cell_not_on_flyweight() -> None:
    factory = default_factory()
    t = factory.get_terrain("mountain")
    # TerrainType has no x/y
    assert not hasattr(t, "x")
    assert not hasattr(t, "y")
    c0 = MapCell(0, 0, t)
    c1 = MapCell(2, 1, t)
    assert c0.terrain is c1.terrain is t
    assert (c0.x, c0.y) == (0, 0)
    assert (c1.x, c1.y) == (2, 1)
    assert c0.render() == "(0,0)^"
    assert c1.render() == "(2,1)^"
    assert c0.render() != c1.render()


def test_render_passes_extrinsic_into_flyweight() -> None:
    t = TerrainType(name="void", movement_cost=0, glyph=" ")
    assert t.render(3, 7) == "(3,7) "
    cell = MapCell(3, 7, t)
    assert cell.render() == t.render(3, 7)
    assert cell.movement_cost == 0


def test_terrain_type_is_immutable() -> None:
    t = TerrainType(name="ice", movement_cost=2, glyph="i")
    with pytest.raises(Exception):
        t.name = "lava"  # type: ignore[misc]
    with pytest.raises(Exception):
        t.movement_cost = 0  # type: ignore[misc]


def test_get_terrain_rejects_empty_name() -> None:
    factory = TerrainFactory()
    with pytest.raises(ValueError, match="name required"):
        factory.get_terrain("  ", movement_cost=1, glyph=".")


def test_first_get_requires_cost_and_glyph() -> None:
    factory = TerrainFactory()
    with pytest.raises(ValueError, match="movement_cost and glyph"):
        factory.get_terrain("lava")
    with pytest.raises(ValueError, match="movement_cost and glyph"):
        factory.get_terrain("lava", movement_cost=2)
    with pytest.raises(ValueError, match="movement_cost and glyph"):
        factory.get_terrain("lava", glyph="L")


def test_negative_movement_cost_rejected() -> None:
    factory = TerrainFactory()
    with pytest.raises(ValueError, match="non-negative"):
        factory.get_terrain("void", movement_cost=-1, glyph=".")


def test_empty_glyph_rejected() -> None:
    factory = TerrainFactory()
    with pytest.raises(ValueError, match="glyph"):
        factory.get_terrain("void", movement_cost=0, glyph="")


def test_clear_empties_cache() -> None:
    factory = default_factory()
    assert factory.cache_size() == 4
    factory.clear()
    assert factory.cache_size() == 0
    assert factory.cached_names() == []


def test_main_runs() -> None:
    main()  # prints + internal asserts
