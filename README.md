# Market Atlas: UK Construction

Work in progress. Joins UK public construction tenders and awards (Find a Tender, Contracts Finder) to the Companies
House register every day. Measures how well each supplier can be matched, how complete each buyer's published data is,
and how much of the market a supplier's own customer list is missing.

> **The CRM in this repo is synthetic.** The supplier *Fernbrook Building Products (fictional)* and all of its reps,
> accounts, contacts, opportunities and results are generated. Public notice and company data are real
> ([ATTRIBUTION.md](ATTRIBUTION.md)).

## Run it

Needs Python 3.12+ and Java 17+ (for PySpark). On Windows, use WSL2.

```bash
pip install -r requirements.txt
python -m pytest -q            # unit tests (including small Spark tests)
scripts/run_sample.sh          # end to end on the committed sample, ~2 minutes on a 2-core machine
scripts/run_full.sh            # fetches notices and the latest Companies House snapshot, then the same pipeline
```

The sample run writes `data/work/sample/data-quality.md`. The full run writes [docs/data-quality.md](docs/data-quality.md)
and [docs/decision-pack.md](docs/decision-pack.md).

### The agent

```bash
python -m atlas.agent.run                                  # fetch since the last run, rebuild, propose, export JSON for the app
python -m atlas.agent.audit <id> approve                   # record a decision in the hash-chained log
python -m atlas.agent.audit <id> reject --reason "…"
scripts/demo_snapshot.sh data/raw/notices 2026-12-01T06:17:00Z   # rebuilds the committed app snapshot offline
```

On GitHub it runs every morning (`.github/workflows/agent-daily.yml`) and publishes the web app to Pages. The
`decide` workflow records a decision from the Actions tab. See [docs/agent-design.md](docs/agent-design.md).

### The web app

Needs Node 22.

```bash
cd app && npm ci
npm run dev            # http://localhost:5173/market-atlas/
npm test               # unit tests, including the MCP tools
npm run build && npm run test:e2e   # Playwright: every page, WCAG 2.1 AA checks with axe, phone widths
```

### The MCP server

Read-only tools over the same snapshot the app shows, for asking questions like
"which must-win projects in Manchester have no CRM contact?".

```bash
cd mcp && npm ci && npm run build
npm run smoke          # starts the server over stdio and calls every tool
```

To use it from an MCP client, point the client at `node /path/to/market-atlas/mcp/dist/server.mjs`.
Tools: `summary`, `find_must_win`, `search_opportunities`, `account`, `territory`, `rep_priorities`,
`proposed_actions`, `buyer_data_health`, `explain_score`. `MARKET_ATLAS_DATA` points it at another export folder.

## Layout

`atlas/ingest` fetches. `atlas/spark` cleans and matches in PySpark. `atlas/synth` generates the synthetic CRM.
`dbt/` builds the DuckDB models and runs the data tests. `atlas/decide` rebalances territories and simulates impact.
`atlas/report` writes the data-quality report and decision pack. `atlas/agent` is the daily agent. `app/` is the web
app and `mcp/` the MCP server.
Design notes are in [docs/](docs/).
