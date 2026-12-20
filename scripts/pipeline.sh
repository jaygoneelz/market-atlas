#!/usr/bin/env bash
# Shared pipeline steps. Expects NOTICES, COMPANIES, WORK and REPORT to be set by the caller.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export ATLAS_WORK="$WORK" ATLAS_COMPANIES="$COMPANIES" ATLAS_DUCKDB="$WORK/atlas.duckdb"
export ATLAS_LOOKUP="$ROOT/data/reference/postcode_district_itl1.csv"
mkdir -p "$WORK"
# the as-of date is the end of the notice window, so staleness and overdue checks line up with the data
export ATLAS_AS_OF="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['window'][1][:10])" "$(dirname "$NOTICES")/manifest.json")"

step() { printf '\n== %s (%s)\n' "$1" "$(date +%H:%M:%S)"; }

step "clean notices (PySpark)"
python3 -m atlas.spark.clean_notices --notices "$NOTICES" --out "$WORK"

step "match award suppliers to Companies House (PySpark)"
python3 -m atlas.spark.resolve --what suppliers --work "$WORK" --companies "$COMPANIES"

if [ -n "${FROZEN_CRM:-}" ]; then
  step "use frozen synthetic CRM from $FROZEN_CRM"
  rm -rf "$WORK/crm" && mkdir -p "$WORK/crm" && cp "$FROZEN_CRM"/*.parquet "$FROZEN_CRM"/settings.json "$WORK/crm/"
else
  step "generate synthetic CRM"
  python3 -m atlas.synth.crm --companies "$COMPANIES" --winners "$WORK/supplier_matches/*.parquet" --out "$WORK/crm" --as-of "$ATLAS_AS_OF"
fi

step "match synthetic CRM to Companies House (PySpark)"
python3 -m atlas.spark.resolve --what crm --work "$WORK" --companies "$COMPANIES"

step "build models, scores and data tests (dbt + DuckDB)"
(cd dbt && dbt build --profiles-dir . --quiet)

step "data-quality report"
python3 -m atlas.report.data_quality --db "$WORK/atlas.duckdb" --manifest "$(dirname "$NOTICES")/manifest.json" \
  --crm-settings "$WORK/crm/settings.json" --out "$REPORT"

step "decide: territory rebalance and impact simulation"
python3 -m atlas.decide.run --db "$WORK/atlas.duckdb"

step "decision pack"
python3 -m atlas.report.decision_pack --db "$WORK/atlas.duckdb" --manifest "$(dirname "$NOTICES")/manifest.json" \
  --out "${DECISION_PACK:-$WORK/decision-pack.md}"
