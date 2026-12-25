# Market Atlas: UK Construction

Every morning this pulls the UK's newly published public construction tenders and contract awards, works out which
real companies won them, scores each one for a building-products supplier, and puts proposed sales actions in a queue
for a person to approve. It runs on free public data and free tools, and anyone can rerun it from a fresh clone.

**Live site:** [jaygoneelz.github.io/market-atlas](https://jaygoneelz.github.io/market-atlas/), rebuilt every morning by
the agent over the last 90 days of notices. Its numbers move daily; the figures in this README come from one fixed
window so they can be reproduced.

> **The CRM in this repo is synthetic.** The supplier *Fernbrook Building Products (fictional)* and all of its reps,
> accounts, contacts, opportunities and results are generated. Public notice and company data are real
> ([ATTRIBUTION.md](ATTRIBUTION.md)). No figure here describes a real company's sales.

## Why I built it

Public procurement data is open but awkward. The same project appears on two government sites under two procurement
regimes. Most winning suppliers are named without a company number. A large share of notices carry only a generic
"construction work" code, and framework ceilings look like contract values. Tools already sell cleaned versions of
this data. I wanted to work through those problems myself, and then take the next step that matters to a sales team:
joining the market to a CRM to show where effort should go and what the CRM is missing.

I treated it as a deployment for a fictional supplier rather than a dataset project: scope, data, model, decisions,
a daily agent, and a plan for rolling it out with a real team.

## How it went, step by step

**1. Scope.** One supplier of building products across five product lines, selling into UK construction. The
questions were: which projects should we chase, which winners aren't in our CRM, are territories fairly loaded, and
can a daily feed of proposed actions help reps? I kept automatic emails and CRM writes out of scope; every action is
approved by a person. ([pilot plan](docs/pilot-plan.md))

**2. Data.** Three months of notices (1 Sept to 1 Dec 2026): 30,152 Find a Tender and 9,552 Contracts Finder
releases, of which 3,294 carried a construction code. They roll up to 2,741 projects. Suppliers are matched to the
Companies House register, and postcodes to regions through the ONS postcode lookup. PySpark does the cleaning and
matching, and dbt on DuckDB builds the models. ([design](docs/design.md), [data-quality report](docs/data-quality.md))

One finding worth knowing if you use this data: Contracts Finder's search API sometimes stops giving a next page
part-way through a date range, with no error. My first fetch lost about one in six of its notices that way. The
fetcher now asks for one day at a time and asks again, in halves, for any window that ends on a full page.

**3. Supplier matching, measured.** Only 30% of award rows carry a company number. To test name-and-postcode matching
I hid the number on the 463 suppliers that have one and matched them blind: 407 were auto-linked and 404 of those
were right (99.3%). Lower-confidence matches go to a review band rather than being trusted.

**4. Scoring.** Each opportunity is scored as value × materials share × chance of winning × product fit. Every
weight is a seed file with its reason written next to it, and the decision pack prints all of them. 2,109
opportunities score to £4,262.2m of materials potential. 29 of them (1.4%) hold 51% of the total score: that's the
must-win list. ([decision pack](docs/decision-pack.md))

**5. Decisions (synthetic CRM).** 345 of the 585 companies that won work in the window aren't in the synthetic CRM.
The generator sets roughly that share, so this shows the method working rather than a finding; with a real customer
list, the same query gives the real gap. Potential per rep varies 104× between the best- and worst-served territories. A bounded rebalance that moves 47 of
300 reps brings that to 39×, without changing headcount. The central case is £1,873.3m of new pipeline for 14.3 rep
FTE of effort. Each of these figures comes from generated CRM data, and the pack shows the cautious and optimistic
cases next to it.

**6. The agent.** A GitHub Actions job runs at 06:17 UTC. It fetches what's new, rebuilds everything, applies three
rules (contact a known winner, create an account for a high-scoring unknown one, brief a rep on a fitting tender),
and publishes the site. If one source is down, it keeps that source's last good data and says so on the site. On a
test run against the live APIs it picked up 173 new notices and made 43 proposals in about three minutes.
([agent design](docs/agent-design.md))

**7. Human approval and audit.** Approve or reject happens in the [`decide` workflow](.github/workflows/decide.yml) or
with `python -m atlas.agent.audit`. A reject needs a reason. Each decision is a line in a hash-chained log, so changing
an earlier line breaks the chain, and the site re-checks it in the browser.

**8. Handover.** A web app for managers and reps, a read-only MCP server so an assistant can answer questions like
"which must-win projects in Manchester have no CRM contact?", a two-page [board memo](docs/board-memo.pdf), and an
[8-week plan](docs/pilot-plan.md) for doing this with a real sales team. There's also a [demo script](docs/demo-script.md).

What I'd change before using it for real decisions is in the board memo: twelve months of data rather than three,
private-sector projects, and a real CRM with sales ops reviewing the matches. Decisions and dead ends along the way
are in [docs/decisions.md](docs/decisions.md).

## Results and where they come from

| Figure | Value | Data | Reproduce with |
|---|---|---|---|
| Construction releases in window | 3,294 of 39,704 | real | `scripts/run_full.sh 2026-09-01 2026-12-01`, then `docs/data-quality.md` §1 |
| Projects after de-duplication | 2,741 | real | same, §1 |
| Blind supplier-match precision (auto band) | 404 of 407, 99.3% | real | same, §2 |
| Opportunities scored / materials potential | 2,109 / £4,262.2m | real values, assumed shares | `docs/decision-pack.md` §1 |
| Must-win share of total score | 29 items, 51% | uses synthetic win rates | decision pack §2 |
| Award winners missing from the CRM | 345 of 585 | **synthetic CRM** | `docs/data-quality.md` §5 |
| Territory imbalance before / after | 104× / 39× (47 reps moved) | **synthetic CRM** | decision pack §4 |
| Central new pipeline / rep FTE | £1,873.3m / 14.3 | **synthetic CRM** | decision pack §6 |
| Agent proposals in the committed snapshot | 66 | **synthetic CRM** | `scripts/demo_snapshot.sh data/raw/notices 2026-12-01T06:17:00Z` |

The full run reads the notices as published, so a fresh fetch of the same window can differ slightly if notices were
corrected afterwards. The committed sample gives the same results on every run.

## Run it

Needs Python 3.12+ and Java 17+ (for PySpark). On Windows, use WSL2.

```bash
pip install -r requirements.txt
python -m pytest -q            # unit tests, including small Spark tests
scripts/run_sample.sh          # end to end on the committed sample, under 2 minutes on a 2-core machine
scripts/run_full.sh            # fetches notices and the latest Companies House snapshot, then the same pipeline
```

The sample run writes `data/work/sample/data-quality.md` and `decision-pack.md`. The full run writes
[docs/data-quality.md](docs/data-quality.md) and [docs/decision-pack.md](docs/decision-pack.md).

### The agent

```bash
python -m atlas.agent.run                                  # fetch since the last run, rebuild, propose, export JSON for the app
python -m atlas.agent.audit <id> approve                   # record a decision in the hash-chained log
python -m atlas.agent.audit <id> reject --reason "…"
scripts/demo_snapshot.sh data/raw/notices 2026-12-01T06:17:00Z   # rebuilds the committed app snapshot offline
```

On GitHub the agent's state (fetched notices, proposals, the decision log) lives on the `agent-state` release, so the
scheduled job never commits to the repo.

### The web app

Needs Node 22.

```bash
cd app && npm ci
npm run dev            # http://localhost:5173/market-atlas/
npm test               # unit tests, including the MCP tools
npm run build && npm run test:e2e   # Playwright: every page, WCAG 2.1 AA checks with axe, phone widths
```

### The MCP server

```bash
cd mcp && npm ci && npm run build
npm run smoke          # starts the server over stdio and calls every tool
```

Point an MCP client at `node /path/to/market-atlas/mcp/dist/server.mjs`. Tools: `summary`, `find_must_win`,
`search_opportunities`, `account`, `territory`, `rep_priorities`, `proposed_actions`, `buyer_data_health`,
`explain_score`. All read-only. `MARKET_ATLAS_DATA` points it at another export folder.

## Tests

72 Python tests, 64 dbt data and unit tests, 41 TypeScript unit tests (app and MCP tools), and 25 Playwright tests
including axe WCAG 2.1 AA checks on every page. CI runs all of them plus the sample pipeline and an MCP smoke test.

## Layout

`atlas/ingest` fetches. `atlas/spark` cleans and matches in PySpark. `atlas/synth` generates the synthetic CRM.
`dbt/` builds the DuckDB models and runs the data tests. `atlas/decide` rebalances territories and simulates impact.
`atlas/report` writes the data-quality report and decision pack. `atlas/agent` is the daily agent. `app/` is the web
app and `mcp/` the MCP server. Design notes are in [docs/](docs/).

## Licence and data

Code: [PolyForm Noncommercial 1.0.0](LICENSE). You're free to use, study and change it for any noncommercial purpose. Commercial use needs my written permission. Versions published before 25 December 2026 were released under MIT. Data sources and their licences: [ATTRIBUTION.md](ATTRIBUTION.md).
