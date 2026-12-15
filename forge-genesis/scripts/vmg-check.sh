#!/usr/bin/env bash
# Memory Mastery 2.3.0. Explicit roots; JSON results; no runtime enforcement claim.
set -euo pipefail
if [[ $# -lt 1 ]]; then
  printf '%s\n' 'Usage: bash vmg-check.sh /absolute/workspace [--all|--provenance|--forget LITERAL]' >&2
  exit 2
fi
FORGE_ROOT="$1"
shift
FORGE_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -eq 0 || ( $# -eq 1 && ( "$1" == "--all" || "$1" == "--provenance" ) ) ]]; then
  set -- audit
elif [[ $# -eq 2 && "$1" == "--forget" ]]; then
  set -- forget --needle "$2"
else
  printf '%s\n' 'Invalid legacy arguments. Prefer memory_tool.py audit or forget --needle-stdin.' >&2
  exit 2
fi
exec python3 "$FORGE_SCRIPT_DIR/memory_tool.py" --root "$FORGE_ROOT" "$@"
