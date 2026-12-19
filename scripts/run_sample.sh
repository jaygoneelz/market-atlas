#!/usr/bin/env bash
# End-to-end run on the committed sample: three months of notices and a regional slice of the register.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export NOTICES="$ROOT/data/sample/notices/*.jsonl.gz"
export COMPANIES="$ROOT/data/sample/companies.parquet"
export WORK="$ROOT/data/work/sample"
export REPORT="$WORK/data-quality.md"
time "$ROOT/scripts/pipeline.sh"
echo "report: $REPORT"
