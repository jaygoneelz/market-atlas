#!/usr/bin/env bash
# Rebuilds app/public/data from the notices already on disk, as one offline agent run.
# The committed snapshot was made with: scripts/demo_snapshot.sh data/raw/notices 2026-12-01T06:17:00Z
set -euo pipefail
cd "$(dirname "$0")/.."

notices=${1:-data/sample/notices}
now=${2:-2026-12-01T06:17:00Z}
companies=data/full/companies.parquet
[[ -f $companies ]] || companies=data/sample/companies.parquet
state=$(mktemp -d)
trap 'rm -rf "$state"' EXIT

python -m atlas.agent.run --state "$state" --companies "$companies" --offline "$notices" --now "$now"
