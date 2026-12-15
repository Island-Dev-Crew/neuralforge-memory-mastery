#!/usr/bin/env bash
# Memory Mastery 2.3.0. Explicit roots; JSON results; no runtime enforcement claim.
set -euo pipefail
if [[ $# -lt 1 ]]; then
  printf '%s\n' 'Usage: bash compile.sh /absolute/workspace prepare|accept --principal PRINCIPAL ...' >&2
  exit 2
fi
FORGE_ROOT="$1"
shift
FORGE_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -eq 0 || ( "$1" != "prepare" && "$1" != "accept" ) ]]; then
  printf '%s\n' 'Choose prepare or accept explicitly; preparation never marks extraction complete.' >&2
  exit 2
fi
exec python3 "$FORGE_SCRIPT_DIR/memory_tool.py" --root "$FORGE_ROOT" "$@"
