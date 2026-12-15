#!/usr/bin/env bash
# Usage: scripts/build_report.sh notebooks/01_patch_model.py  -> reports/01_patch_model.pdf
set -euo pipefail
cd "$(dirname "$0")/.."
src="$1"; base=$(basename "${src%.py}")
uv run jupytext --to ipynb --output "notebooks/$base.ipynb" "$src" >/dev/null
# Fail (leaving the existing PDF untouched) if any notebook cell raises.
log=$(mktemp)
if ! uv run jupyter nbconvert --to html --execute --no-input --ExecutePreprocessor.timeout=3000 \
  --output-dir reports/html "notebooks/$base.ipynb" >"$log" 2>&1; then
  grep -E "Error|Traceback" -A12 "$log" | tail -40
  echo "FAILED: $src (PDF not rebuilt)" >&2; rm -f "$log"; exit 1
fi
rm -f "$log"
/snap/bin/chromium --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="reports/$base.pdf" "file://$PWD/reports/html/$base.html" >/dev/null 2>&1
echo "reports/$base.pdf"
