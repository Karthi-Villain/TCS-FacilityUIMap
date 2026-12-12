#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_BIN="${SCRIPT_DIR}/backend/.venv/bin/python"

if [[ ! -x "${PY_BIN}" ]]; then
  PY_BIN="python3.11"
fi

exec "${PY_BIN}" "${SCRIPT_DIR}/run_aio.py" "$@"
