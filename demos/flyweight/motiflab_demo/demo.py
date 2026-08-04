"""Flyweight pattern · sim map tiles.

Intrinsic (shared): TerrainType name, movement_cost, glyph — cached by factory.
Extrinsic (per client): cell (x, y) on MapCell or passed into render().

Many MapCells point at few TerrainType instances. Identity of the flyweight is
shared; position is never stored on the terrain type.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TerrainType:
    """Flyweight — intrinsic state only. Immutable so the cache can share safely."""

    name: str
    movement_cost: int
    glyph: str

    def render(self, x: int, y: int) -> str:
        """Combine intrinsic glyph with extrinsic coordinates for a display line."""
        return f"({x},{y}){self.glyph}"


class TerrainFactory:
    """Flyweight factory — one TerrainType instance per unique key (name)."""

    def __init__(self) -> None:
        self._cache: dict[str, TerrainType] = {}

    def get_terrain(
        self,
        name: str,
        *,
        movement_cost: int | None = None,
        glyph: str | None = None,
    ) -> TerrainType:
        """Return a shared TerrainType. First call for a name defines cost/glyph."""
        key = name.strip()
        if not key:
            raise ValueError("terrain name required")
        if key in self._cache:
            return self._cache[key]
        if movement_cost is None or glyph is None:
            raise ValueError(
                f"unknown terrain {key!r}: movement_cost and glyph required on first get"
            )
        if movement_cost < 0:
            raise ValueError("movement_cost must be non-negative")
        if not glyph:
            raise ValueError("glyph required")
        terrain = TerrainType(name=key, movement_cost=movement_cost, glyph=glyph)
        self._cache[key] = terrain
        return terrain

    def cached_names(self) -> list[str]:
        return sorted(self._cache)

    def cache_size(self) -> int:
        return len(self._cache)

    def clear(self) -> None:
        self._cache.clear()


@dataclass(slots=True)
class MapCell:
    """Client — holds extrinsic (x, y) and a reference to shared TerrainType."""

    x: int
    y: int
    terrain: TerrainType

    def render(self) -> str:
        return self.terrain.render(self.x, self.y)

    @property
    def movement_cost(self) -> int:
        return self.terrain.movement_cost


def default_factory() -> TerrainFactory:
    """Stock factory with a few terrain flyweights pre-registered."""
    factory = TerrainFactory()
    factory.get_terrain("grass", movement_cost=1, glyph=".")
    factory.get_terrain("water", movement_cost=3, glyph="~")
    factory.get_terrain("mountain", movement_cost=5, glyph="^")
    factory.get_terrain("road", movement_cost=1, glyph="#")
    return factory


def build_sample_map(factory: TerrainFactory) -> list[MapCell]:
    """Build a small grid: many cells, few shared terrain instances."""
    # 4x3 sketch: rows of grass/road with water and mountain accents
    layout = [
        "grass",
        "grass",
        "road",
        "water",
        "grass",
        "road",
        "road",
        "mountain",
        "water",
        "grass",
        "mountain",
        "road",
    ]
    width = 4
    cells: list[MapCell] = []
    for i, name in enumerate(layout):
        x, y = i % width, i // width
        cells.append(MapCell(x=x, y=y, terrain=factory.get_terrain(name)))
    return cells


def main() -> None:
    factory = default_factory()
    cells = build_sample_map(factory)

    print("pattern: Flyweight · domain: sim map tiles")
    print(f"cells: {len(cells)} · terrain flyweights: {factory.cache_size()}")
    print("cached:", ", ".join(factory.cached_names()))

    # Identity: all grass cells share one object
    grass_cells = [c for c in cells if c.terrain.name == "grass"]
    assert len(grass_cells) >= 2
    assert all(c.terrain is grass_cells[0].terrain for c in grass_cells)

    # Extrinsic differs; intrinsic is shared
    a, b = grass_cells[0], grass_cells[1]
    assert (a.x, a.y) != (b.x, b.y)
    assert a.terrain is b.terrain
    assert a.render() != b.render()
    assert a.movement_cost == b.movement_cost == 1

    # Factory reuses on subsequent get without re-specifying cost/glyph
    again = factory.get_terrain("water")
    assert again is factory.get_terrain("water", movement_cost=99, glyph="X")
    assert again.movement_cost == 3  # first definition wins; cache hit ignores kwargs

    # Mini map dump
    width = 4
    for y in range(3):
        row = "".join(cells[y * width + x].terrain.glyph for x in range(width))
        print(f"  row {y}: {row}")

    print("OK: intrinsic shared · extrinsic per client")


if __name__ == "__main__":
    main()
