# Market Atlas: UK Construction — design

Working name, to be confirmed. This is an independent project I'm building in my own time.

## Why it exists

Public construction work in the UK is published in two places, Find a Tender and Contracts Finder. Both describe the companies that win it differently from how Companies House records them. Commercial tender platforms already aggregate this data, some with free tiers. Market Atlas isn't trying to replace them. It's an open, reproducible version where every match and score can be inspected, built around one question: how much of the real market is missing from a supplier's own customer list?

Market Atlas does the join every day on real data, keeps the history, and publishes how each match and score was made.

On top of it sits the harder problem I want to work through: a supplier's own CRM never lines up with the market. Names are typed differently, records are duplicated and stages go stale. I simulate that with a clearly labelled **synthetic CRM** for a fictional supplier, *Fernbrook Building Products (fictional)*. I then match it to the real market, measure what it's missing, and run a daily agent that proposes actions for a person to approve or reject. The synthetic layer is the stand-in for "plug in your own CRM". The public market layer is real either way.

## Known problems it deals with, openly

UK procurement data and the tools built on it have documented weaknesses. Market Atlas can't fix the source data, but it handles each one in the open and measures it:

1. **Suppliers don't map to real companies.** Most buyers and suppliers have no identifier, and names are often brands or project names. → Every supplier is matched to Companies House with a confidence score. Match accuracy is published, measured against the notices that do carry Companies House numbers.
2. **Award notices go missing or arrive late.** → Tenders closed more than 12 months ago with no award are flagged, and each buyer gets a **data-health score**: award coverage, share with values, share with supplier ids, median publication lag.
3. **CPV codes are unreliable, so alerts are noisy.** → Relevance uses the notice text as well as the CPV code, and flags CPV/description mismatches. The agent caps proposals per person per day, and each one needs approval.
4. **Values and dates are often missing.** → Gaps are filled with labelled estimates, never shown as fact. Every total shows its real vs estimated share.
5. **Two procurement regimes run side by side** (Procurement Act notices since 24 Feb 2025, older regulations until those procedures finish). → One model handles both, with the regime stored per project.

Plus one thing for real users: **bring your own customer list.** Upload a CSV in the browser, and it's matched against real award winners with the same matching code. You see which active contractors in your region aren't on your list. The data never leaves your machine. The synthetic CRM is just the sample file.

I'll keep a dated decision log (`docs/decisions.md`) as I go, so the reasoning behind the data choices, matching thresholds and scoring weights stays visible.

> Every CRM-derived number in this project (accounts held, reps, opportunities, win rates, pipeline, revenue) comes from synthetic data I generated. None of it describes a real company's performance.

## 1. Data sources

All of these were opened and tested on 15 Dec 2026.

| Source | What it gives | Licence | Access | Size checked | Updates |
|---|---|---|---|---|---|
| Find a Tender (FTS) OCDS API | Public procurement notices (planning, tender, award), CPV codes, values, buyer, and awarded suppliers, often with Companies House numbers (`GB-COH-…`) | Open Government Licence v3 (stated in API responses and the developer page) | `GET /api/1.0/ocdsReleasePackages?updatedFrom=…&limit=100&cursor=…`, no key, honours `Retry-After` on 429/503 | 494 releases updated on 14 Dec 2026, 37 with a CPV 45 (construction works) code | Continuous |
| Contracts Finder OCDS API | Lower-value public contract notices in the same OCDS shape | OGL v3 (in API responses) | `GET /Published/Notices/OCDS/Search?publishedFrom=…&limit=100&cursor=…`, no key, wait 5 min after a 403 | 792 notices published 7–14 Dec 2026, 45 with CPV 45 | Continuous |
| Companies House Free Company Data Product | Every live UK company: name, number, registered address and postcode, status, up to 4 SIC codes | Not under OGL. Companies House says it imposes no rules on how register information is used. I'll attribute it anyway. | Monthly ZIP of CSVs (one 470 MB file or 7 parts) | Part 1 of 7: 849,999 companies, 84,300 with SIC 41/42/43 (construction). The extract keeps 686,677: construction and related SIC codes plus every company named by number in a notice. | Monthly, within 5 working days of month end |
| ONS "Output in the construction industry" | GB monthly construction output by sector, current prices and volume | OGL v3 (ONS: all content under OGL unless stated) | One xlsx (532 KB) | One workbook | Monthly (last 11 Dec 2026, next 15 Jan 2027). **Not used in the end:** it is national output by sector, and nothing in the scoring needed it. A per-region scaling would be the place to add it. |

**Checked and excluded:**

- **planning.data.gov.uk `planning-application`.** The dataset has 0 entities today, so there's nothing to use.
- **Planning London Datahub API.** It works with no key and holds 10,000+ applications, updated daily by the GLA. But no licence is stated: data.gov.uk lists "Licence: Not set". I won't use it unless the GLA confirms open terms in writing.

**Personal data rule:** contact-point names, emails and phone numbers in tender notices are dropped at ingestion. All Contact objects are synthetic people. No officer or PSC data from Companies House is used.

Postcodes are placed in regions with the ONS National Statistics Postcode Lookup (August 2026), and the map uses ONS ITL1 boundaries (January 2021), both under the Open Government Licence (see [ATTRIBUTION.md](../ATTRIBUTION.md)).

## 2. Data model

It's laid out like an ontology: object types, link types and action types.

```
Buyer ──issues──▶ Project ◀──awarded_to── Account ◀──owns── Rep ──covers──▶ Territory
                    │                         │                              ▲
                    │ scored as               │ has                          │ contains
                    ▼                         ▼                              │
               Opportunity ──for──▶ Account  Contact               PostcodeArea
                    │
                    └──proposes──▶ ProposedAction ──decided_by──▶ AuditEntry
```

| Object | Key | Real or synthetic | Main properties |
|---|---|---|---|
| Project | `ocid` | Real (FTS/CF) | title, CPV codes, stage (planning/tender/award), value £ (may be missing), buyer, location postcode, deadline, notice URL |
| Buyer | PPON/COH id or normalised name | Real | name, type, postcode |
| Account | Companies House number | Real (construction SIC) plus CRM fields that are synthetic | name, postcode, SIC, region; *synthetic:* in_crm, owner rep, last activity, history |
| CrmAccount | `crm_id` | **Synthetic**, messy on purpose | name as typed by reps, postcode (sometimes missing), duplicates |
| Contact | `contact_id` | **Synthetic** (generated people) | role, account, last touched |
| Rep | `rep_id` | **Synthetic** (~300) | territory, capacity hours/week |
| Territory | `territory_id` | Synthetic boundaries over real UK regions | postcode areas, headcount |
| Opportunity | `opp_id` | **Synthetic** history + real-project-linked new ones | account, project?, stage, value, created/updated dates, outcome |
| ProposedAction | hash of rule+project+account | Generated by the agent | type, text, potential £, evidence links, confidence, status |
| AuditEntry | sequence | Generated by approvals | who, when, decision, reason, proposal hash |

Links: `Project.awarded_to → Account` comes from real award notices. `CrmAccount.resolves_to → Account` comes from entity resolution, with a confidence score. `Opportunity.for → Account` and `Opportunity.on → Project` are synthetic or agent-made.

Actions: `approve_action` and `reject_action` are the only writes. They append to the audit log, and nothing is ever sent outside the system.

## 3. Pipeline layers

| Layer | Engine | What happens |
|---|---|---|
| raw | Python ingest | API pages and CSVs stored as-is, with a fetch manifest (source, time, cursor, row count, checksum) |
| cleaned | PySpark (local mode) | Flatten OCDS JSON, explode CPV codes, normalise names (case, punctuation, LTD/LIMITED, "T/A"), postcodes, money; drop personal contact fields |
| resolved | PySpark + rapidfuzz | Entity resolution CRM ↔ Companies House and award supplier ↔ Companies House (below) |
| joined | DuckDB SQL via dbt | Ontology tables: project, account, crm_account, opportunity, link tables |
| scored | DuckDB SQL via dbt | Potential, win probability, relevance, score, must-win flag, territory rollups |

**Entity resolution:**

- Blocking on postcode district + first significant name token, with a fallback block on name only.
- Features: token-set ratio, Jaro-Winkler, exact postcode, SIC agreement.
- Confidence = a weighted sum of those features (weights documented), banded **≥0.90 auto-link**, **0.70–0.90 review**, **<0.70 no match**.
- Exact `GB-COH` ids on award notices short-circuit to confidence 1.0.
- Measured two ways. On synthetic CRM, the generator knows the true company number, which gives precision and recall. On real data, I'll hide the `GB-COH` id on award suppliers, match by name, and compare.

**Data-quality tests: dbt tests, plus pytest for Python.**

- dbt tests sit next to the SQL models they guard: unique keys, not-null, accepted values, relationships, and custom range checks. They read like the expectations a data engineer would review, and they run in CI in seconds on DuckDB.
- pytest covers parsing, normalisation, matching and agent logic.
- I chose this over Great Expectations because it's one less heavy framework, and dbt is a gap I want to close anyway.
- A generated `data-quality.md` report shows CRM coverage gaps: market accounts or projects with no CRM match, CRM records with no market match, duplicates found, missing fields, and stale stages.

## 4. Scoring logic

Every number lives in `dbt/seeds/` (one readable CSV per table) and is printed next to its value in the generated
`docs/decision-pack.md`. Nothing is learned in a black box.

```
score = potential_gbp × p_win × relevance

potential_gbp = value × materials_share[CPV group]
                (missing, shared or suspect value → CPV-group median, marked "estimated";
                 framework/DPS ceilings × framework_value_factor)

p_win         = (wins_tier + 2) / (closed_tier + 10)          # Beta(2,8) prior, tier = CRM relationship
                × not_in_crm_factor   if the winning company isn't in the CRM
                base rate × tender_stage_factor for tenders not yet awarded
                capped at p_win_cap                           # win history is synthetic

relevance     = best product-line weight from the most specific matching CPV prefix,
                raised by keywords in the notice text where they name a product line (0–1)
```

- **Must-win:** the smallest set of opportunities holding half of total score, ranked by score.
- **Territory imbalance:** market potential (value × materials share × relevance) per rep, reported as max/min ratio and rep-weighted Gini.
- **Rebalance:** reps reallocated in proportion to potential with headcount fixed, at least 2 per territory, and no team changing by more than half in one step.
- **Rep weekly list:** top 10 items per rep. Account owners keep their accounts; unowned items rotate across the territory's reps, must-win first.
- **Impact simulation:** cautious, central and optimistic cases for items worked, new pipeline, expected value of materials packages, FTE needed, and FTE freed by closing stale opportunities. Each assumption is shown beside its three values.

## 5. Stack

- **Python 3.12:** PySpark 3.5 in local mode (needs Java 17), DuckDB, dbt-duckdb, rapidfuzz, Faker (synthetic CRM), pytest.
- **Agent:** Python, run daily by GitHub Actions on the free tier, for a public repo.
- **Web app:** React + TypeScript + Vite, Vitest, Playwright + axe-core (WCAG 2.1 AA), hosted on GitHub Pages. Same conventions as my Slip Ledger app.
- **MCP server:** TypeScript, read-only tools over the published data snapshot.
- **Run time:** `scripts/run_sample` runs end to end in under 15 minutes on a laptop, using one month of notices, the construction subset of one Companies House region, and the full synthetic CRM. `scripts/run_full` runs everything.

## 6. Repo layout

```
market-atlas/
  atlas/
    ingest/              ocds.py, fetch_notices.py, companies_house.py
    geo/                 postcode → ITL1 lookup and the map shapes
    spark/               clean_notices.py, resolve.py, udfs.py
    matching/            normalise.py, score.py
    synth/               crm.py (fictional supplier, seeded)
    sample/              builds the committed sample
    decide/              rebalance.py, simulate.py, run.py
    report/              data_quality.py, decision_pack.py
    agent/               run.py, rules.py, audit.py, export.py, state.py
  dbt/                   seeds (assumptions), models/{staging,intermediate,marts,decide}, tests, macros
  tests/                 pytest
  app/                   React + TypeScript web app; e2e/ holds the Playwright and axe tests
  mcp/                   read-only MCP server
  data/sample/           small committed sample; data/crm/ the frozen synthetic CRM
  docs/                  design, agent design, decisions, pilot plan, data-quality report, decision pack
  scripts/               run_sample, run_full, pipeline, dbt, demo_snapshot, ci/state.sh
  .github/workflows/     ci.yml, agent-daily.yml, decide.yml
  ATTRIBUTION.md
```

The agent's own state (fetched notices, proposals, the decision log) is not in the repo: it lives on the `agent-state` release (see [agent-design.md](agent-design.md)).

## 7. Real vs synthetic

| Real (public, licensed) | Synthetic (generated, labelled everywhere) |
|---|---|
| Projects, buyers, values, CPV, stages, awards (FTS, CF) | The supplier itself and its product lines |
| Companies (name, number, postcode, SIC) | CRM accounts as typed by reps (typos, duplicates, gaps) |
| Award links project → company | Contacts (fake people only) |
| GB construction output (ONS) | Reps, territories' assignment, capacity |
| | Opportunities, win/loss history, stages, pipeline, revenue |
| | Materials-share and relevance tables (assumptions, not data) |

**One judgement call for you.** The synthetic CRM refers to *real* company names, because that's what makes matching and the agent's proposals realistic. It also means the app shows invented sales history next to real firms. My recommendation:

- Keep real names for market facts.
- Badge every CRM-derived field "synthetic".
- Show a fixed banner on every page.
- Never show synthetic win/loss figures for a single named company in the public app; aggregate them by segment instead.

The alternative is to pseudonymise company names in the public build only.
