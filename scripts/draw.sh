#!/usr/bin/env bash
# draw.sh - one-shot wrapper: generate the SVG, then optionally render a PNG.
#
# Usage:
#   ./scripts/draw.sh examples/case1-library-three-column/spec.json -o out/uc1.svg
#   ./scripts/draw.sh examples/case2-community-both-sides/spec.json -o out/uc2.svg
#
# All arguments are forwarded verbatim to gen_use_case.py, so every flag in
# README.md works here too. PNG rendering is attempted only if node + resvg exist;
# otherwise it is skipped silently (the SVG is the real deliverable).

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"

if ! command -v "$PY" >/dev/null 2>&1; then
  echo "error: python interpreter '$PY' not found. Set PYTHON=python or PYTHON=python3." >&2
  exit 2
fi

export PYTHONIOENCODING=utf-8

echo "== generate SVG =="
"$PY" "$HERE/gen_use_case.py" "$@" || exit $?

# optional PNG
if command -v node >/dev/null 2>&1; then
  OUT=""
  prev=""
  for a in "$@"; do
    if [ "$prev" = "-o" ]; then OUT="$a"; fi
    prev="$a"
  done
  if [ -n "$OUT" ]; then
    echo "== render PNG (optional) =="
    (cd "$HERE" && node render_svg2png.js "$OUT") || echo "note: PNG skipped"
  fi
else
  echo "== node not found, PNG skipped (SVG is enough) =="
fi
