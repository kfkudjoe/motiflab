#!/usr/bin/env bash
# motiflab root smoke — walls + meta pytest + doctor + smoke:true demos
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

# --- demos with smoke: true: host pytest → docker build → docker run --rm ---
mapfile -t SMOKE_DEMOS < <(python3 - <<'PY'
from motiflab.registry import load_registry
for demo_id, meta in sorted(load_registry().items()):
    if meta.smoke:
        print(demo_id)
PY
)

if [[ "${#SMOKE_DEMOS[@]}" -gt 0 ]]; then
  if ! docker info >/dev/null 2>&1; then
    echo "FAIL: docker required when smoke demos present" >&2
    exit 3
  fi
  for demo_id in "${SMOKE_DEMOS[@]}"; do
    echo "--- smoke demo: ${demo_id} ---"
    demo_dir="demos/${demo_id}"
    if [[ ! -d "${demo_dir}" ]]; then
      echo "FAIL: missing demos/${demo_id}" >&2
      exit 1
    fi
    python3 -m pytest "${demo_dir}/tests" -q
    tag="motiflab-${demo_id}:local"
    # Prefer local base; set MOTIFLAB_ALLOW_PULL=1 to allow docker pull on first build.
    if [[ "${MOTIFLAB_ALLOW_PULL:-0}" != "1" ]]; then
      docker build --pull=false -t "${tag}" "${demo_dir}"
    else
      docker build -t "${tag}" "${demo_dir}"
    fi
    docker run --rm "${tag}"
    echo "smoke-demo: OK ${demo_id}"
  done
fi

VER=$(python3 -c "from motiflab import __version__; print(__version__)")
if [[ "$VER" == "0.1.0" ]]; then
  echo "OK: motiflab-mvp1"
elif [[ "$VER" == "0.0.0" ]]; then
  echo "OK: motiflab-mvp0"
else
  echo "OK: motiflab-mvp${VER%%.*}"
fi
