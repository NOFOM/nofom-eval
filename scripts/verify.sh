#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
set -euo pipefail
cd "$(dirname "$0")/.."
mode="${1:---unit}"
if [[ "$mode" != '--unit' && "$mode" != '--full' ]]; then
  echo 'Usage: bash scripts/verify.sh --unit | --full /absolute/output-tmpfs new-report.json' >&2
  exit 2
fi
uv sync --locked
if [[ "$mode" == '--unit' ]]; then
  uv run --locked pytest -q -m 'not requires_docker'
  echo 'UNIT TESTS ONLY. Docker and retinal conformance are not established.'
else
  : "${2:?Provide the dedicated 64 MiB tmpfs output root}"
  : "${3:?Provide a new synthetic smoke report filename}"
  uv run --locked nofom-eval --preflight --output-root "$2"
  report_xml="$(mktemp)"
  trap 'rm -f "$report_xml"' EXIT
  uv run --locked pytest -q -rs --junitxml="$report_xml"
  uv run --locked python - "$report_xml" <<'PYTEST_GATE'
import sys, xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot()
if root.findall('.//skipped'):
    raise SystemExit('FULL VERIFICATION FAILED: skipped tests are not accepted')
PYTEST_GATE
  uv run --locked python scripts/demo.py --output-root "$2" --report "$3"
fi
