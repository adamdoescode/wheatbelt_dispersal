#!/usr/bin/env bash
# Usage: scripts/build_report.sh notebooks/01_patch_model.py  -> reports/01_patch_model.pdf
set -euo pipefail
cd "$(dirname "$0")/.."
src="$1"; base=$(basename "${src%.py}")
uv run jupytext --to ipynb --output "notebooks/$base.ipynb" "$src" >/dev/null
uv run jupyter nbconvert --to html --execute --no-input --ExecutePreprocessor.timeout=3000 \
  --output-dir reports/html "notebooks/$base.ipynb" 2>&1 | grep -E "Error|error|Traceback" -A8 || true
/snap/bin/chromium --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="reports/$base.pdf" "file://$PWD/reports/html/$base.html" >/dev/null 2>&1
echo "reports/$base.pdf"
