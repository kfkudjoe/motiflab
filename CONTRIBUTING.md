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
- Dual-write product → private teaching KB **forbidden**
- Product brand is **motiflab** only · no prior-program brands

## Public-release hygiene (E7b)

Thin law: **PREP scrub → GO private → push → GO public** · never public-first ·
separate human GOs per hop when not explicitly collapsed.

| Rule |
|------|
| No host absolute paths (`/home/…`) in docs or code comments shipped to remote |
| No private KB paths in public-facing docs |
| No book PDFs · no REF curriculum dumps · no solution manuals |
| LICENSE MIT present |
| Smoke pin green before any remote push |
| KB dual-plane teaching SoT stays **private** · **product only** may be public |

| Hop | Meaning |
|-----|---------|
| PREP | Scrub green · pin green · LICENSE · no PDF · no host paths |
| Private | Create private remote · push `main` + tags + retain `feature/*` |
| Public | Visibility flip only after private · separate GO |

**Remote (after E7b):** `https://github.com/kfkudjoe/motiflab`

## Smoke

```bash
./scripts/smoke.sh
# floor pin: OK: motiflab-mvp3
```
