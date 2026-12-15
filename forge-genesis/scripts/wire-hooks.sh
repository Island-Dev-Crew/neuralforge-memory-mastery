#!/usr/bin/env bash
# Retired entry point: fail closed without reading or writing memory.
set -euo pipefail
printf '%s\n' 'Runtime hooks are not installed by 2.3.0. Read docs/adapters.md, obtain explicit approval, and integrate scoped select output in the host yourself.' >&2
exit 2
