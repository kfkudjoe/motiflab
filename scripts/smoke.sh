#!/usr/bin/env bash
# motiflab root smoke — chassis walls + meta pytest + doctor
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# --- walls ---
if find . -name '*.pdf' 2>/dev/null | grep -q .; then
  echo "FAIL: PDF in product tree" >&2
  exit 1
fi
# Ban tokens in product surfaces (registry.yaml, README, demos — not meta source that documents bans)
if grep -RInE 'nullbane|SE-002' \
  --exclude-dir=.git --exclude-dir=.venv --exclude-dir='*.egg-info' \
  --exclude-dir=__pycache__ --exclude-dir=tests --exclude-dir=src \
  --exclude='smoke.sh' --exclude='*.pyc' . 2>/dev/null | grep -q .; then
  echo "FAIL: banned brand/archive string" >&2
  exit 1
fi
if grep -RInE 'REF-BOOK|algospec\.catalog' \
  --exclude-dir=.git --exclude-dir=.venv --exclude-dir='*.egg-info' \
  --exclude-dir=__pycache__ --exclude-dir=tests --exclude-dir=src \
  --exclude='smoke.sh' --exclude='*.pyc' . 2>/dev/null | grep -q .; then
  echo "FAIL: book/catalog-embed string in docs/demos" >&2
  exit 1
fi
# Absolute home-path bleed in docs/demos (not src)
if grep -RInE '/home/[a-zA-Z0-9._-]+/' \
  --exclude-dir=.git --exclude-dir=.venv --exclude-dir='*.egg-info' \
  --exclude-dir=__pycache__ --exclude-dir=tests --exclude-dir=src \
  --exclude='smoke.sh' --exclude='*.pyc' . 2>/dev/null | grep -q .; then
  echo "FAIL: absolute home path in docs/demos" >&2
  exit 1
fi

# --- meta install ---
[[ -d .venv ]] || python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -q

python3 -c "from motiflab import __version__; print('version', __version__)"

# --- meta pytest ---
python3 -m pytest tests/ -q

# --- doctor ---
motiflab doctor

# --- no demos required for mvp0 ---
# When demos exist with smoke: true, extend loop: host pytest → docker build → docker run --rm
DEMOS_N=$(motiflab list | grep -cve '^(no demos' || true)
if [[ "${DEMOS_N}" -gt 0 ]] && motiflab list 2>/dev/null | grep -qv 'no demos'; then
  if ! docker info >/dev/null 2>&1; then
    echo "FAIL: docker required when demos present" >&2
    exit 3
  fi
  # Optional selected smoke demos handled in later MVPs via registry smoke: true
fi

VER=$(python3 -c "from motiflab import __version__; print(__version__)")
if [[ "$VER" == "0.0.0" ]]; then
  echo "OK: motiflab-mvp0"
else
  echo "OK: motiflab-mvp0"
fi
