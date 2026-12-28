#!/usr/bin/env bash
# Headless gate shared by local runs and the pull-request workflow. It never
# installs TensorFlow, captures the screen, or sends a key.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Pinned so a new tool release cannot change the gate's result between runs.
# RUFF_VERSION matches the ruff-pre-commit rev in .pre-commit-config.yaml.
PYTEST_VERSION="8.4.2"
RUFF_VERSION="0.16.7"
MYPY_VERSION="2.5.0"

if command -v uv >/dev/null 2>&1; then
  HAVE_UV=1
elif command -v python3 >/dev/null 2>&1; then
  HAVE_UV=0
else
  echo "ci-local.sh: need uv or python3 on PATH" >&2
  exit 1
fi

step() {
  printf '==> %s\n' "$1"
}

# Without uv, the active python3 must already have pytest, numpy,
# opencv-python-headless, pandas, ruff and mypy installed; a missing tool fails
# the gate instead of being skipped.
tool() {
  if [ "$HAVE_UV" -eq 1 ]; then
    uv run --no-project "$@"
    return
  fi
  while [ "$1" = "--with" ]; do
    shift 2
  done
  if [ "$1" = "python" ]; then
    shift
  fi
  python3 "$@"
}

if [ "$HAVE_UV" -eq 1 ]; then
  # Checks that uv.lock matches pyproject.toml without downloading the locked
  # TensorFlow and TFLearn wheels.
  step "uv lock --check"
  uv lock --check
else
  step "uv lock --check skipped: uv is not on PATH"
fi

step "pytest tests"
tool --with "pytest==$PYTEST_VERSION" --with numpy --with opencv-python-headless \
  --with pandas python -m pytest tests -q

step "ruff check src tests"
tool --with "ruff==$RUFF_VERSION" python -m ruff check src tests

step "mypy src/policy.py src/config.py tests"
tool --with "mypy==$MYPY_VERSION" --with "pytest==$PYTEST_VERSION" --with numpy \
  python -m mypy src/policy.py src/config.py tests

step "compileall src tests"
tool python -m compileall -q src tests

step "headless gate passed"
