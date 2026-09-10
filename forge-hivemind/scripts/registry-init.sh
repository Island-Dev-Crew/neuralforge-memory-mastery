#!/usr/bin/env bash
# Local pending-review registry; no authority or access grants.
set -euo pipefail
if [[ $# -ne 3 ]]; then
  printf '%s\n' 'Usage: bash registry-init.sh /absolute/workspace PRINCIPAL RUNTIME' >&2
  exit 2
fi
FORGE_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$FORGE_SCRIPT_DIR/memory_tool.py" --root "$1" registry-init --principal "$2" --runtime "$3"
