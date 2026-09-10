#!/usr/bin/env bash
# Explicit bounded local snapshot. No arbitrary external target is accepted.
set -euo pipefail
if [[ $# -ne 1 ]]; then
  printf '%s\n' 'Usage: bash backup.sh /absolute/workspace' >&2
  exit 2
fi
FORGE_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$FORGE_SCRIPT_DIR/memory_tool.py" --root "$1" snapshot
