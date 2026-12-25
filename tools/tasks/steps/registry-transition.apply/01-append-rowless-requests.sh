#!/usr/bin/env bash
set -euo pipefail
python3 tools/tasks/registry_transition/registry_transition.py apply \
  --root "${GITHUB_WORKSPACE:-$PWD}" \
  --receipt-out "${RUNNER_TEMP:-/tmp}/registry-transition-batch.json"
