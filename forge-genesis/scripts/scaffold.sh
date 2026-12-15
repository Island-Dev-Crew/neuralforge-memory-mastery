#!/usr/bin/env bash
# Memory Mastery 2.3.0. Explicit roots; JSON results; no runtime enforcement claim.
set -euo pipefail
if [[ $# -lt 1 ]]; then
  printf '%s\n' 'Usage: bash scaffold.sh /absolute/fresh-workspace [--plan]' \
    'Start with --plan to list proposed paths. Omitting it writes the new store.' >&2
  exit 2
fi
FORGE_ROOT="$1"
shift
FORGE_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$FORGE_SCRIPT_DIR/memory_tool.py" --root "$FORGE_ROOT" init "$@"
