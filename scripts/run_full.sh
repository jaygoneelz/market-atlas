#!/usr/bin/env bash
# Full run: fetch notices for the window, download the latest Companies House snapshot, run everything.
# Usage: scripts/run_full.sh [START] [END]   (dates YYYY-MM-DD, END exclusive; default: the last 3 full months)
# SKIP_FETCH=1 reuses data already in data/raw and data/full.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
START="${1:-$(date -d "$(date +%Y-%m-01) -3 months" +%Y-%m-%d)}"
END="${2:-$(date +%Y-%m-01)}"

if [ "${SKIP_FETCH:-0}" != "1" ]; then
  python3 -m atlas.ingest.fetch_notices --start "$START" --end "$END" --out data/raw/notices
  python3 -m atlas.ingest.companies_house --out data/full/companies.parquet --notices data/raw/notices
fi

export NOTICES="$ROOT/data/raw/notices/*.jsonl.gz"
export COMPANIES="$ROOT/data/full/companies.parquet"
export WORK="$ROOT/data/work/full"
export REPORT="$ROOT/docs/data-quality.md"
export DECISION_PACK="$ROOT/docs/decision-pack.md"
time "$ROOT/scripts/pipeline.sh"
