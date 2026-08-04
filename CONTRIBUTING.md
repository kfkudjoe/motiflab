# Contributing · motiflab

## Flow

| Rule | Detail |
|------|--------|
| Integration | `main` only |
| Work | `feature/NNN-<slug>` · **retain forever** after merge (do not delete) |
| Forbidden | long-lived `mvp/*` branches · force-push `main` · submodule chassis |
| Pins | annotated tags + smoke line `OK: motiflab-mvpN` |

## Demo land rule (card-gate)

A `demos/<pattern-slug>/` package may land only when the matching KB catalog **primary** card is **accepted**. Do not embed encyclopedia prose from the teaching KB.

## Demo contract

| Piece | Required |
|-------|----------|
| `Dockerfile` | single image · pin `python:3.12-alpine` unless noted |
| CLI | `python -m motiflab_demo` or equivalent |
| `tests/` | pytest · host-runnable |
| Isolation | no compose dependency on sibling demos · no published ports by default |

## Walls

- No `*.pdf` · no book code paste  
- No absolute machine-home paths in committed docs/code
- Registry YAML stays thin (ids + one-line intent)  

## Smoke

```bash
./scripts/smoke.sh
```
