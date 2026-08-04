# motiflab

Small **instructive dockerized demos** of object-oriented design patterns — one pattern per package under `demos/`.

This is a **demo monorepo**, not a pattern encyclopedia. Teaching catalog cards live in a private knowledge base; this product only ships runnable demos after matching cards are accepted.

## Status

| Item | Value |
|------|--------|
| Pin | `OK: motiflab-mvp0` (chassis) |
| Pattern demos | **none yet** (card-gate) |
| Stack | Python 3.11+ · pytest · Docker per demo (when demos land) |

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
motiflab doctor
motiflab list
./scripts/smoke.sh
```

## CLI

| Command | Role |
|---------|------|
| `motiflab list [-v]` | demo ids |
| `motiflab doctor` | registry ↔ disk coherence |
| `motiflab test [--demo ID]` | meta or per-demo pytest |
| `motiflab build <id>` | `docker build` one demo |
| `motiflab run <id>` | `docker run --rm` one demo |
| `motiflab smoke-one <id>` | test + build + run |

## Layout

```
demos/registry.yaml     # thin id → cat_ood pointer (no lectures)
demos/<pattern-slug>/   # Dockerfile · CLI · tests (when unlocked)
src/motiflab/           # meta CLI
scripts/smoke.sh
```

## Walls

- No PDF / book dumps in this tree  
- No absolute machine-home paths in docs or code
- No git submodules as chassis  
- No multi-service compose-all mesh (demos are individual containers)  
- Dual-write of product code into the private teaching KB is forbidden  

## License

MIT — see [LICENSE](LICENSE).
