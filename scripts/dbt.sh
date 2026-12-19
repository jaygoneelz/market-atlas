#!/usr/bin/env bash
# Run dbt against one pipeline's work directory: scripts/dbt.sh full|sample <dbt args>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="${1:?full or sample}"; shift
export ATLAS_WORK="$ROOT/data/work/$RUN" ATLAS_DUCKDB="$ROOT/data/work/$RUN/atlas.duckdb"
export ATLAS_LOOKUP="$ROOT/data/reference/postcode_district_itl1.csv"
if [ "$RUN" = sample ]; then
  export ATLAS_COMPANIES="$ROOT/data/sample/companies.parquet" NOTICES_DIR="$ROOT/data/sample/notices"
else
  export ATLAS_COMPANIES="$ROOT/data/full/companies.parquet" NOTICES_DIR="$ROOT/data/raw/notices"
fi
export ATLAS_AS_OF="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['window'][1][:10])" "$NOTICES_DIR/manifest.json")"
cd "$ROOT/dbt" && dbt "$@" --profiles-dir .
