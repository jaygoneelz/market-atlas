# Decision pack

Generated 2026-12-20 02:30 UTC by `python -m atlas.report.decision_pack`. Opportunities come from public notices updated 2026-09-01 to 2026-12-01.

> Project values, buyers, winners and locations are **real public data**. Win rates, CRM coverage, reps, territories and anything priced in revenue come from the **synthetic CRM** of the fictional supplier and describe no real company. Every assumption is listed in section 7 next to its value.

## 1. How each opportunity is scored

```
score = potential_gbp × p_win × relevance
potential_gbp = value × materials_share[CPV group]   (framework/DPS values × framework_value_factor)
p_win = smoothed win rate for the account's CRM relationship tier
        × not_in_crm_factor if the winner isn't in the CRM, or base rate × tender_stage_factor for tenders not yet awarded
        capped at p_win_cap
relevance = best product-line weight from the most specific CPV code, or from keywords in the notice text
```
The product line shown is the one with that best weight. When lines tie (common for general building codes) and the notice text doesn't break the tie, it shows `several` rather than picking one.

2,012 opportunities scored: awards won by a known company plus tenders not yet awarded. Their combined market potential is £4,206.0m. 306 use an estimated value (missing, shared or suspect in the notice); 479 are frameworks or DPS; 60 have a published value of £100m or more.

| Kind | Opportunities | Market potential | Score | Mean p_win |
|---|---|---|---|---|
| award | 849 | £1,011.3m | £135.5m | 0.148 |
| tender | 1,163 | £3,194.7m | £346.1m | 0.108 |

CPV codes on their own were often not enough: 37.0% of projects carry only a generic construction code, and in 6.4% the notice text names product lines that the specific CPV codes don't cover.

Win rates by relationship tier (synthetic CRM, Beta(2,8) prior):

| Tier | Won | Closed | Win rate |
|---|---|---|---|
| none | 888 | 6,362 | 0.140 |
| weak | 2,088 | 11,206 | 0.186 |
| all | 6,854 | 31,631 | 0.217 |
| active | 2,448 | 9,567 | 0.256 |
| strong | 1,430 | 4,496 | 0.318 |

## 2. Must-win list

The smallest set holding half of the total score: **27 opportunities (1.3% of all) hold 50.8% of the score**. Public construction value is very concentrated, so a short list carries most of the potential. 'Confirm scope' marks a published value of £100m or more: several of these look like programme or framework ceilings rather than one contract, so a person should confirm before acting.

| # | Project | Kind | Buyer | Winner | Product line | Value used | Value basis | Value | p_win | Relevance | Score |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | WSFT - Capital - New Hospital Programme | award | West Suffolk NHS Foundation Trust | DRAGADOS UK LIMITED | insulation | £837.6m | reported | confirm scope | 0.186 | 0.6 | £32.8m |
| 2 | Reactive, Void Property and Roofing Repairs | tender | London and Quadrant Housing Trust | – | several | £453.0m | reported | confirm scope | 0.108 | 0.9 | £17.7m |
| 3 | HMCTS Loughborough Magistrates Court 296/23/9903 | award | Ministry of Justice | GALLIFORD TRY CONSTRUCTION LIMITED | several | £481.4m | reported | confirm scope | 0.098 | 0.9 | £14.8m |
| 4 | New Hospital Programme - Hospital 2.0 Alliance (H2A) Framework Call-Of | award | The Queen Elizabeth Hospital King's Lynn NHS Foundation Trust | SKANSKA CONSTRUCTION UK LIMITED | several | £402.0m | reported · framework | confirm scope | 0.098 | 0.7 | £11.0m |
| 5 | SJM2 – Contractor Procurement – Main Works | tender | The Crown Estate | – | several | £322.0m | reported | confirm scope | 0.108 | 0.7 | £9.8m |
| 6 | Refurbishment and Modernisation (RM4S) - Scotland Framework Agreement | tender | LHC Procurement Group | – | several | £225.0m | reported · framework | confirm scope | 0.108 | 1.0 | £9.8m |
| 7 | New Hospital Programme - Hospital 2.0 Alliance (H2A) Framework Call-Of | award | North West Anglia NHS Foundation Trust | KIER CONSTRUCTION LIMITED | several | £246.0m | reported · framework | confirm scope | 0.14 | 0.7 | £9.6m |
| 8 | HMCTS Worthing Magistrates and County Court Chiller Replacement BPRN 1 | award | Ministry of Justice | KIER CONSTRUCTION LIMITED | several | £213.4m | reported | confirm scope | 0.14 | 0.7 | £8.3m |
| 9 | Pre-Development Services in Relation to The Marina village Development | award | Westmorland and Furness Council | MUSE PLACES LIMITED | several | £300.5m | reported | confirm scope | 0.098 | 0.7 | £8.2m |
| 10 | Responsive repairs, Void Refurbishment and Planned Works Programme | tender | St Albans City and District Council | – | timber_joinery | £200.0m | reported | confirm scope | 0.108 | 0.9 | £7.8m |
| 11 | HE1076 Wiltshire Council Machine Surfacing Term Contract | tender | Wiltshire Council | – | concrete_aggregates | £200.0m | reported | confirm scope | 0.108 | 0.9 | £7.8m |
| 12 | EEM0053 - Fire Safety, Fire Doors and Building Remediation Works Frame | tender | EFFICIENCY EAST MIDLANDS LIMITED | – | timber_joinery | £200.0m | reported · framework | confirm scope | 0.108 | 1.0 | £7.6m |
| 13 | Surfacing Works for Gloucestershire County Council 2027 to 2031(35) | tender | Gloucestershire County Council- | – | concrete_aggregates | £192.0m | reported | confirm scope | 0.108 | 0.9 | £7.5m |
| 14 | Development Partner for the Blackpool Central Housing Regeneration Are | tender | Blackpool Borough Council | – | concrete_aggregates | £300.0m | reported | confirm scope | 0.108 | 0.9 | £7.3m |
| 15 | Four Year Framework Agreement for Main Building Contractors for New Bu | tender | Link Group | – | several | £210.0m | reported · framework | confirm scope | 0.108 | 0.8 | £7.3m |
| 16 | Bus Shelters, RTPI and Associated Services Y26014 | tender | Kent County Council (t/a Procurement Services) | – | several | £240.0m | reported · framework | confirm scope | 0.108 | 0.7 | £7.3m |
| 17 | MOD Feltham Development Agreement | tender | Defence Infrastructure Organisation | – | several | £475.0m | reported | confirm scope | 0.108 | 0.4 | £7.2m |
| 18 | South West Wales Regional Civil Engineering Contractors Framework 2027 | tender | Carmarthenshire County Council | – | concrete_aggregates | £200.0m | reported · framework | confirm scope | 0.108 | 0.9 | £6.8m |
| 19 | Extra Care Housing Development  - Edinburgh House | tender | Portsmouth City Council | – | concrete_aggregates | £280.0m | reported | confirm scope | 0.108 | 0.9 | £6.8m |
| 20 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.108 | 0.8 | £6.8m |
| 21 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.108 | 0.8 | £6.8m |
| 22 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.108 | 0.8 | £6.8m |
| 23 | Codi Group Construction Framework | tender | Codi Group Ltd | – | several | £187.5m | reported · framework | confirm scope | 0.108 | 0.8 | £6.5m |
| 24 | C-26-001 Public Transport Shelter Improvement Programme (Bus and Tram) | tender | South Yorkshire Mayoral Combined Authority | – | several | £181.3m | reported | confirm scope | 0.108 | 0.8 | £6.3m |
| 25 | Highways Works Term Contract (HWTC) 23261HE (Tender Stage) | tender | London Borough of Ealing | – | concrete_aggregates | £140.0m | reported | confirm scope | 0.108 | 0.9 | £5.5m |
| 26 | PfH Heating Solutions Framework | tender | Procurement for Housing | – | drainage_groundworks | £177.0m | reported · framework | confirm scope | 0.108 | 0.8 | £5.4m |
| 27 | In-Vitro Diagnostics, Point of Care Testing & Pathology Services Proje | tender | SUPPLY CHAIN COORDINATION LIMITED | – | several | £175.8m | reported · framework | confirm scope | 0.108 | 0.7 | £5.3m |

## 3. Accounts with the most awarded potential

| # | Company | Registered office region | In CRM | Awards | Value | Score |
|---|---|---|---|---|---|---|
| 1 | DRAGADOS UK LIMITED | London | yes | 1 | £837.6m | £32.8m |
| 2 | KIER CONSTRUCTION LIMITED | North West | yes | 3 | £461.3m | £18.0m |
| 3 | GALLIFORD TRY CONSTRUCTION LIMITED | London | **no** | 5 | £498.1m | £15.4m |
| 4 | SKANSKA CONSTRUCTION UK LIMITED | East of England | **no** | 1 | £402.0m | £11.0m |
| 5 | MUSE PLACES LIMITED | London | **no** | 2 | £301.1m | £8.2m |
| 6 | MORGAN SINDALL CONSTRUCTION & INFRASTRUCTURE LTD | London | yes | 3 | £89.6m | £5.2m |
| 7 | AUREOS HIGHWAYS LIMITED | London | yes | 2 | £159.1m | £4.7m |
| 8 | WILLMOTT DIXON CONSTRUCTION LIMITED | East of England | **no** | 3 | £109.7m | £3.2m |
| 9 | CCG (SCOTLAND) LIMITED | Scotland | yes | 1 | £49.0m | £2.9m |
| 10 | MULALLEY & CO. LIMITED | London | yes | 3 | £75.6m | £2.5m |
| 11 | BALFOUR BEATTY GROUP LIMITED | London | yes | 1 | £68.7m | £2.5m |
| 12 | VINCI BUILDING LIMITED | East of England | **no** | 1 | £51.8m | £1.8m |
| 13 | FORMATION DESIGN & BUILD LIMITED | London | yes | 1 | £27.5m | £1.4m |
| 14 | OGILVIE CONSTRUCTION LIMITED | Scotland | yes | 1 | £11.6m | £1.2m |
| 15 | BUGLER DEVELOPMENTS LIMITED | East of England | **no** | 1 | £27.4m | £964k |

## 4. Territories: potential per rep and a rebalance on the same headcount

Market potential (value × materials share × relevance, real data) set against synthetic headcount. 75 opportunities (£129.3m) have no postcode or region and are left unassigned.

Potential per rep varies **104× between the best- and worst-served territories** (Gini 0.35). Moving 46 of 300 reps brings that to 39× (Gini 0.18). The move keeps headcount at 300, keeps at least 2 reps per territory, and changes no team by more than half, so it is a first step, not the end state.

**Limitation:** three months of public-sector notices is a thin base for moving people. One large framework can swing a territory. I would want at least 12 months, plus private-sector project data, before acting on this.

| Territory | Reps now | Proposed | Change | Potential | Per rep now | Per rep proposed |
|---|---|---|---|---|---|---|
| TLI-01 | 5 | 7 | +2 | £300.3m | £60.1m | £42.9m |
| TLH-02 | 12 | 18 | +6 | £412.2m | £34.3m | £22.9m |
| TLG-01 | 6 | 9 | +3 | £189.4m | £31.6m | £21.0m |
| TLK-01 | 5 | 7 | +2 | £124.6m | £24.9m | £17.8m |
| TLM-01 | 17 | 25 | +8 | £385.6m | £22.7m | £15.4m |
| TLL-01 | 15 | 22 | +7 | £271.7m | £18.1m | £12.3m |
| TLJ-02 | 15 | 20 | +5 | £238.5m | £15.9m | £11.9m |
| TLD-01 | 16 | 20 | +4 | £245.7m | £15.4m | £12.3m |
| TLF-01 | 14 | 18 | +4 | £214.6m | £15.3m | £11.9m |
| TLI-05 | 8 | 10 | +2 | £117.6m | £14.7m | £11.8m |
| TLJ-04 | 9 | 11 | +2 | £129.4m | £14.4m | £11.8m |
| TLK-02 | 11 | 12 | +1 | £148.1m | £13.5m | £12.3m |
| TLH-01 | 10 | 10 | +0 | £126.9m | £12.7m | £12.7m |
| TLD-02 | 14 | 14 | +0 | £166.0m | £11.9m | £11.9m |
| TLI-04 | 16 | 15 | -1 | £185.3m | £11.6m | £12.4m |
| TLG-02 | 11 | 10 | -1 | £118.3m | £10.8m | £11.8m |
| TLJ-01 | 10 | 9 | -1 | £104.7m | £10.5m | £11.6m |
| TLC-01 | 12 | 10 | -2 | £121.0m | £10.1m | £12.1m |
| TLI-03 | 6 | 5 | -1 | £56.1m | £9.3m | £11.2m |
| TLE-01 | 11 | 7 | -4 | £89.0m | £8.1m | £12.7m |
| TLE-02 | 12 | 7 | -5 | £80.1m | £6.7m | £11.4m |
| TLJ-03 | 18 | 9 | -9 | £112.5m | £6.2m | £12.5m |
| TLF-02 | 17 | 9 | -8 | £83.0m | £4.9m | £9.2m |
| TLH-03 | 13 | 7 | -6 | £46.3m | £3.6m | £6.6m |
| TLI-02 | 17 | 9 | -8 | £9.8m | £578k | £1.1m |

## 5. Weekly priority lists

295 reps get a list (up to 10 items; 1,710 items in total, 27 must-win). An account's CRM owner gets its items wherever the work is (accounts stay with their owner); everything else rotates across the reps of the territory that holds most of its potential.

Example, rep R0124:

| # | Must-win | Item | Action | Value | p_win | Score |
|---|---|---|---|---|---|---|
| 1 | yes | WSFT - Capital - New Hospital Programme | Contact the account about this awarded project | £837.6m | 0.186 | £32.8m |
| 2 |  | CONTRACT AWARD NOTICE - FDIS - Helensburgh Whole House Refur | Create the account in the CRM and contact them about this awarded project | £1.2m | 0.098 | £49k |
| 3 |  | NRW/21219 St Andrews MSCP - Structural Repairs | Brief: identify likely bidders before the deadline | £600k | 0.108 | £23k |
| 4 |  | 2026-10 Building Works, Supplies & Services including specia | Contact the account about this awarded project | £150k | 0.186 | £11k |
| 5 |  | Estates Capital Project - Emmetts & Walmer and Fant Oast - M | Create the account in the CRM and contact them about this awarded project | £432k | 0.098 | £9k |
| 6 |  | Refurbishment of The Cedars, North Walsham and Reconstructio | Brief: identify likely bidders before the deadline | £150k | 0.108 | £3k |
| 7 |  | Gorleston Cliffs Play Area Improvement Works | Brief: identify likely bidders before the deadline | £69k | 0.108 | £1k |
| 8 |  | Emergency Light Replacement Works at Riding House | Contact the account about this awarded project | £14k | 0.318 | £1k |

## 6. Impact if the lists are worked (one notice window)

These are expected values from scored items, not a forecast. 'Expected value of materials packages' is the expected value of the materials packages if each item is pursued, using the synthetic win rates; real figures need the supplier's own win history.

| Result | Cautious | Central | Optimistic |
|---|---|---|---|
| Priority items worked | 513.0 | 855.0 | 1,197.0 |
| New pipeline (items not already covered by the CRM) | £782.6m | £1,792.1m | £3,192.4m |
| Expected value of materials packages | £101.8m | £233.5m | £416.4m |
| Rep FTE needed to work them | 11.1 | 13.9 | 13.0 |
| Rep FTE freed by closing stale opportunities | 8.5 | 13.2 | 22.6 |

Assumptions behind each case:

| Assumption | Cautious | Central | Optimistic | Unit | Why |
|---|---|---|---|---|---|
| worked_share | 0.3 | 0.5 | 0.7 | share | Share of priority items reps actually work in the window |
| hours_per_item | 8.0 | 6.0 | 4.0 | hours | Rep time to research, contact and follow up one item (the cautious case assumes more hours) |
| materials_share_shift | -0.1 | 0.0 | 0.1 | points | Shift applied to every materials-share assumption, to show how much the result rests on it |
| stale_close_hours | 0.25 | 0.25 | 0.25 | hours | Time to close out one stale opportunity in the CRM |
| stale_chase_hours_per_week | 0.2 | 0.3 | 0.5 | hours/week | Time a stale opportunity costs a rep each week while it stays open (reminders, reporting) |
| weeks | 13.0 | 13.0 | 13.0 | weeks | Length of the notice window the opportunities came from |

## 7. All scoring assumptions

| Name | Value | Unit | Why |
|---|---|---|---|
| framework_value_factor | 0.25 | multiplier | Framework and DPS values are ceilings shared across several suppliers and years, so only a quarter counts towards one opportunity (assumption) |
| must_win_share | 0.5 | share | Must-win list = the smallest set of opportunities holding half of total score |
| not_in_crm_factor | 0.7 | multiplier | Account not in the CRM: no relationship to build on, so its tier rate is cut by 30% (assumption) |
| open_tender_grace_days | 90.0 | days | Tenders whose deadline passed more than 90 days before the as-of date with no award are treated as stale, not open |
| p_win_cap | 0.9 | probability | No opportunity is treated as more than 90% likely |
| tender_stage_factor | 0.5 | multiplier | Tender stage: the winning contractor isn't known yet, so the supplier must first back the right bidder (assumption) |
| value_check_gbp | 100000000.0 | GBP | Values of £100m or more are flagged 'confirm scope': several look like programme or framework ceilings rather than one contract (e.g. a court chiller replacement published at £213m). They still count |
| win_prior_losses | 8.0 | count | Second half of the Beta(2,8) prior |
| win_prior_wins | 2.0 | count | Beta(2,8) prior: pulls small segments towards a 20% win rate so a tier with few closed deals can't claim 0% or 100% |

Materials share by CPV group. I found no public per-trade figure (the ONS construction output price indices weight materials inside each project type but don't publish the shares), so these are my assumptions. The simulation shifts all of them by ±10 points.

| CPV prefix | Group | Materials share | Why |
|---|---|---|---|
| 45 | Construction work (generic code) | 0.35 | My assumption: midpoint across trades, used when the notice only gives the generic code |
| 451 | Site preparation and groundwork | 0.25 | My assumption: plant and labour heavy |
| 452 | New build and civil engineering | 0.4 | My assumption: structure and envelope are materials heavy |
| 4523 | Pipelines, roads and utilities | 0.4 | My assumption: aggregates, pipe and surfacing |
| 4526 | Roofing and specialist trades | 0.45 | My assumption: roofing is materials heavy |
| 453 | Building installation (M&E) | 0.35 | My assumption: equipment plus labour |
| 454 | Building completion and finishing | 0.4 | My assumption: joinery and finishes |
| 455 | Plant hire with operator | 0.05 | My assumption: almost no materials |

Product-line relevance weights by CPV prefix and the text keywords are in `dbt/seeds/`.
