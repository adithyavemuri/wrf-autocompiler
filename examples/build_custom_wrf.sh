#!/usr/bin/env bash
# Compile a compatible fork, leaving your ordinary WRF installation untouched.
# Example (replace URL/SHA; existing Git authentication is required):
# WRF_BUILD_ROOT="$PWD/../research-build" bash examples/build_custom_wrf.sh URL SHA
set -Eeuo pipefail
readonly PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
repository="${1:?Supply the WRF Git repository URL or local path}"
reference="${2:?Supply the full commit SHA (or a deliberate tag/branch)}"
shift 2
: "${WRF_BUILD_ROOT:?Choose a separate WRF_BUILD_ROOT for this source/configuration}"
exec bash "$PROJECT_DIR/build_wrf.sh" \
  --compiler gnu --dependencies local --parallel dmpar \
  --target em_real --nesting basic --wps yes \
  --wrf-repository "$repository" --wrf-ref "$reference" "$@"
