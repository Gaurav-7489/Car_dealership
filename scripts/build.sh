#!/usr/bin/env bash
# Re-mirror the Framer site into this repository.
# usage: scripts/build.sh            (run from the repository root)
# Requires python3. Optionally set EXTRA_URLS to a file of extra asset URLs to fetch.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(mktemp -d)"
python3 "$ROOT/scripts/mirror.py" "$OUT" "${EXTRA_URLS:-$ROOT/scripts/extra-assets.txt}"
python3 "$ROOT/scripts/fetch_cms.py" "$OUT"
python3 "$ROOT/scripts/finalize.py" "$OUT"
python3 "$ROOT/scripts/rebrand.py" "$OUT"
# Replace site files (keep repo files like README, scripts, config).
find "$ROOT" -maxdepth 1 -name '*.html' -delete
rm -rf "$ROOT/assets" "$ROOT/blog" "$ROOT/inventory" "$ROOT/legal-pages"
cp -R "$OUT"/. "$ROOT"/
rm -rf "$OUT"
echo "Done. Preview with: python3 scripts/serve.py"
