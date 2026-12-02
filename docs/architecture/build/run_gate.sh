#!/usr/bin/env bash
# Thin wrapper kept for Linux/macOS users. All logic is in tools/run_gate.py (PA-14).
# Configure with SUA_PG_ADMIN_DSN, PGPASSWORD, LINT_IMPORTS; see the header of tools/run_gate.py.
set -euo pipefail
cd "$(dirname "$0")/.."
exec "${PYTHON:-python3}" tools/run_gate.py "$@"
