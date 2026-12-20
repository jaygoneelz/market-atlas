# Decision pack

Generated 2026-12-20 03:14 UTC by `python -m atlas.report.decision_pack`. Opportunities come from public notices updated 2026-09-01 to 2026-12-01.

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

2,109 opportunities scored: awards won by a known company plus tenders not yet awarded. Their combined market potential is £4,262.2m. 311 use an estimated value (missing, shared or suspect in the notice); 524 are frameworks or DPS; 60 have a published value of £100m or more.

| Kind | Opportunities | Market potential | Score | Mean p_win |
|---|---|---|---|---|
| award | 937 | £1,063.0m | £133.8m | 0.147 |
| tender | 1,172 | £3,199.2m | £348.5m | 0.109 |

CPV codes on their own were often not enough: 36.8% of projects carry only a generic construction code, and in 6.2% the notice text names product lines that the specific CPV codes don't cover.

Win rates by relationship tier (synthetic CRM, Beta(2,8) prior):

| Tier | Won | Closed | Win rate |
|---|---|---|---|
| none | 876 | 6,538 | 0.134 |
| weak | 2,147 | 11,176 | 0.192 |
| all | 6,895 | 31,644 | 0.218 |
| active | 2,320 | 9,215 | 0.252 |
| strong | 1,552 | 4,715 | 0.329 |

## 2. Must-win list

The smallest set holding half of the total score: **29 opportunities (1.4% of all) hold 50.5% of the score**. Public construction value is very concentrated, so a short list carries most of the potential. 'Confirm scope' marks a published value of £100m or more: several of these look like programme or framework ceilings rather than one contract, so a person should confirm before acting.

| # | Project | Kind | Buyer | Winner | Product line | Value used | Value basis | Value | p_win | Relevance | Score |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | HMCTS Loughborough Magistrates Court 296/23/9903 | award | Ministry of Justice | GALLIFORD TRY CONSTRUCTION LIMITED | several | £481.4m | reported | confirm scope | 0.134 | 0.9 | £20.3m |
| 2 | Reactive, Void Property and Roofing Repairs | tender | London and Quadrant Housing Trust | – | several | £453.0m | reported | confirm scope | 0.109 | 0.9 | £17.8m |
| 3 | WSFT - Capital - New Hospital Programme | award | West Suffolk NHS Foundation Trust | DRAGADOS UK LIMITED | insulation | £837.6m | reported | confirm scope | 0.094 | 0.6 | £16.5m |
| 4 | New Hospital Programme - Hospital 2.0 Alliance (H2A) Framework Call-Of | award | The Queen Elizabeth Hospital King's Lynn NHS Foundation Trust | SKANSKA CONSTRUCTION UK LIMITED | several | £402.0m | reported · framework | confirm scope | 0.094 | 0.7 | £10.6m |
| 5 | SJM2 – Contractor Procurement – Main Works | tender | The Crown Estate | – | several | £322.0m | reported | confirm scope | 0.109 | 0.7 | £9.8m |
| 6 | Refurbishment and Modernisation (RM4S) - Scotland Framework Agreement | tender | LHC Procurement Group | – | several | £225.0m | reported · framework | confirm scope | 0.109 | 1.0 | £9.8m |
| 7 | Dungeness Site boiler & ancillary equipment removal | award | Nuclear Restoration Services Limited | AUREOS HIGHWAYS LIMITED | concrete_aggregates | £147.0m | reported | confirm scope | 0.329 | 0.8 | £9.7m |
| 8 | Pre-Development Services in Relation to The Marina village Development | award | Westmorland and Furness Council | MUSE PLACES LIMITED | several | £300.5m | reported | confirm scope | 0.094 | 0.7 | £7.9m |
| 9 | Responsive repairs, Void Refurbishment and Planned Works Programme | tender | St Albans City and District Council | – | timber_joinery | £200.0m | reported | confirm scope | 0.109 | 0.9 | £7.8m |
| 10 | HE1076 Wiltshire Council Machine Surfacing Term Contract | tender | Wiltshire Council | – | concrete_aggregates | £200.0m | reported | confirm scope | 0.109 | 0.9 | £7.8m |
| 11 | EEM0053 - Fire Safety, Fire Doors and Building Remediation Works Frame | tender | EFFICIENCY EAST MIDLANDS LIMITED | – | timber_joinery | £200.0m | reported · framework | confirm scope | 0.109 | 1.0 | £7.6m |
| 12 | Surfacing Works for Gloucestershire County Council 2027 to 2031(35) | tender | Gloucestershire County Council- | – | concrete_aggregates | £192.0m | reported | confirm scope | 0.109 | 0.9 | £7.5m |
| 13 | Development Partner for the Blackpool Central Housing Regeneration Are | tender | Blackpool Borough Council | – | concrete_aggregates | £300.0m | reported | confirm scope | 0.109 | 0.9 | £7.4m |
| 14 | Four Year Framework Agreement for Main Building Contractors for New Bu | tender | Link Group | – | several | £210.0m | reported · framework | confirm scope | 0.109 | 0.8 | £7.3m |
| 15 | Bus Shelters, RTPI and Associated Services Y26014 | tender | Kent County Council (t/a Procurement Services) | – | several | £240.0m | reported · framework | confirm scope | 0.109 | 0.7 | £7.3m |
| 16 | MOD Feltham Development Agreement | tender | Defence Infrastructure Organisation | – | several | £475.0m | reported | confirm scope | 0.109 | 0.4 | £7.2m |
| 17 | South West Wales Regional Civil Engineering Contractors Framework 2027 | tender | Carmarthenshire County Council | – | concrete_aggregates | £200.0m | reported · framework | confirm scope | 0.109 | 0.9 | £6.9m |
| 18 | Extra Care Housing Development  - Edinburgh House | tender | Portsmouth City Council | – | concrete_aggregates | £280.0m | reported | confirm scope | 0.109 | 0.9 | £6.9m |
| 19 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.109 | 0.8 | £6.9m |
| 20 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.109 | 0.8 | £6.9m |
| 21 | Contractor Services Framework Agreement | tender | Caledonian Maritime Assets Ltd (Utility) | – | several | £225.0m | reported · framework | confirm scope | 0.109 | 0.8 | £6.9m |
| 22 | Codi Group Construction Framework | tender | Codi Group Ltd | – | several | £187.5m | reported · framework | confirm scope | 0.109 | 0.8 | £6.5m |
| 23 | New Hospital Programme - Hospital 2.0 Alliance (H2A) Framework Call-Of | award | North West Anglia NHS Foundation Trust | KIER CONSTRUCTION LIMITED | several | £246.0m | reported · framework | confirm scope | 0.094 | 0.7 | £6.5m |
| 24 | C-26-001 Public Transport Shelter Improvement Programme (Bus and Tram) | tender | South Yorkshire Mayoral Combined Authority | – | several | £181.3m | reported | confirm scope | 0.109 | 0.8 | £6.3m |
| 25 | GB-Milton Keynes: Provision of Retrofit and Decarbonisation Works | award | Amplius Living | LOVELL PARTNERSHIPS LIMITED | insulation | £84.0m | reported |  | 0.192 | 0.9 | £5.8m |
| 26 | HMCTS Worthing Magistrates and County Court Chiller Replacement BPRN 1 | award | Ministry of Justice | KIER CONSTRUCTION LIMITED | several | £213.4m | reported | confirm scope | 0.094 | 0.7 | £5.6m |
| 27 | Highways Works Term Contract (HWTC) 23261HE (Tender Stage) | tender | London Borough of Ealing | – | concrete_aggregates | £140.0m | reported | confirm scope | 0.109 | 0.9 | £5.5m |
| 28 | PfH Heating Solutions Framework | tender | Procurement for Housing | – | drainage_groundworks | £177.0m | reported · framework | confirm scope | 0.109 | 0.8 | £5.4m |
| 29 | In-Vitro Diagnostics, Point of Care Testing & Pathology Services Proje | tender | SUPPLY CHAIN COORDINATION LIMITED | – | several | £175.8m | reported · framework | confirm scope | 0.109 | 0.7 | £5.4m |

## 3. Accounts with the most awarded potential

| # | Company | Registered office region | In CRM | Awards | Value | Score |
|---|---|---|---|---|---|---|
| 1 | GALLIFORD TRY CONSTRUCTION LIMITED | London | yes | 5 | £498.0m | £21.1m |
| 2 | DRAGADOS UK LIMITED | London | **no** | 1 | £837.6m | £16.5m |
| 3 | KIER CONSTRUCTION LIMITED | North West | **no** | 3 | £461.3m | £12.1m |
| 4 | AUREOS HIGHWAYS LIMITED | London | yes | 2 | £159.1m | £11.1m |
| 5 | SKANSKA CONSTRUCTION UK LIMITED | East of England | **no** | 1 | £402.0m | £10.6m |
| 6 | MUSE PLACES LIMITED | London | **no** | 2 | £301.1m | £7.9m |
| 7 | LOVELL PARTNERSHIPS LIMITED | London | yes | 1 | £84.0m | £5.8m |
| 8 | MORGAN SINDALL CONSTRUCTION & INFRASTRUCTURE LTD | London | yes | 3 | £89.6m | £5.4m |
| 9 | WILLMOTT DIXON CONSTRUCTION LIMITED | East of England | **no** | 3 | £109.7m | £3.1m |
| 10 | MULALLEY & CO. LIMITED | London | yes | 3 | £75.6m | £2.6m |
| 11 | CCG (SCOTLAND) LIMITED | Scotland | yes | 1 | £49.0m | £2.1m |
| 12 | FORMATION DESIGN & BUILD LIMITED | London | yes | 1 | £27.5m | £1.9m |
| 13 | BUGLER DEVELOPMENTS LIMITED | East of England | yes | 1 | £27.4m | £1.9m |
| 14 | BALFOUR BEATTY GROUP LIMITED | London | yes | 1 | £68.7m | £1.8m |
| 15 | VINCI BUILDING LIMITED | East of England | **no** | 1 | £51.8m | £1.8m |

## 4. Territories: potential per rep and a rebalance on the same headcount

Market potential (value × materials share × relevance, real data) set against synthetic headcount. 75 opportunities (£129.3m) have no postcode or region and are left unassigned.

Potential per rep varies **104× between the best- and worst-served territories** (Gini 0.35). Moving 47 of 300 reps brings that to 39× (Gini 0.17). The move keeps headcount at 300, keeps at least 2 reps per territory, and changes no team by more than half, so it is a first step, not the end state.

**Limitation:** three months of public-sector notices is a thin base for moving people. One large framework can swing a territory. I would want at least 12 months, plus private-sector project data, before acting on this.

| Territory | Reps now | Proposed | Change | Potential | Per rep now | Per rep proposed |
|---|---|---|---|---|---|---|
| TLI-01 | 5 | 7 | +2 | £300.7m | £60.1m | £43.0m |
| TLH-02 | 12 | 18 | +6 | £412.1m | £34.3m | £22.9m |
| TLG-01 | 6 | 9 | +3 | £189.6m | £31.6m | £21.1m |
| TLK-01 | 5 | 7 | +2 | £124.7m | £24.9m | £17.8m |
| TLM-01 | 17 | 25 | +8 | £385.5m | £22.7m | £15.4m |
| TLL-01 | 15 | 22 | +7 | £274.6m | £18.3m | £12.5m |
| TLJ-02 | 15 | 22 | +7 | £268.7m | £17.9m | £12.2m |
| TLF-01 | 14 | 18 | +4 | £225.5m | £16.1m | £12.5m |
| TLD-01 | 16 | 20 | +4 | £246.6m | £15.4m | £12.3m |
| TLI-05 | 8 | 9 | +1 | £117.1m | £14.6m | £13.0m |
| TLJ-04 | 9 | 11 | +2 | £129.6m | £14.4m | £11.8m |
| TLK-02 | 11 | 12 | +1 | £151.0m | £13.7m | £12.6m |
| TLH-01 | 10 | 10 | +0 | £128.2m | £12.8m | £12.8m |
| TLD-02 | 14 | 13 | -1 | £166.2m | £11.9m | £12.8m |
| TLI-04 | 16 | 15 | -1 | £187.8m | £11.7m | £12.5m |
| TLG-02 | 11 | 10 | -1 | £118.5m | £10.8m | £11.9m |
| TLJ-01 | 10 | 9 | -1 | £104.8m | £10.5m | £11.6m |
| TLC-01 | 12 | 10 | -2 | £120.8m | £10.1m | £12.1m |
| TLI-03 | 6 | 5 | -1 | £56.0m | £9.3m | £11.2m |
| TLE-01 | 11 | 7 | -4 | £89.5m | £8.1m | £12.8m |
| TLE-02 | 12 | 7 | -5 | £83.3m | £6.9m | £11.9m |
| TLJ-03 | 18 | 9 | -9 | £112.5m | £6.2m | £12.5m |
| TLF-02 | 17 | 9 | -8 | £83.3m | £4.9m | £9.3m |
| TLH-03 | 13 | 7 | -6 | £46.3m | £3.6m | £6.6m |
| TLI-02 | 17 | 9 | -8 | £9.8m | £578k | £1.1m |

## 5. Weekly priority lists

296 reps get a list (up to 10 items; 1,763 items in total, 29 must-win). An account's CRM owner gets its items wherever the work is (accounts stay with their owner); everything else rotates across the reps of the territory that holds most of its potential.

Example, rep R0247:

| # | Must-win | Item | Action | Value | p_win | Score |
|---|---|---|---|---|---|---|
| 1 | yes | HMCTS Loughborough Magistrates Court 296/23/9903 | Contact the account about this awarded project | £481.4m | 0.134 | £20.3m |
| 2 |  | HMP Onley: Windows and New Cell Doors - BPRN 582/23/10146 | Contact the account about this awarded project | £8.8m | 0.134 | £426k |
| 3 |  | The provision of Mechanical Services for Sutton Housing Part | Brief: identify likely bidders before the deadline | £12.0m | 0.109 | £275k |
| 4 |  | HMP Holme House - Roof Replacement & Smoke Ventilation BPRN: | Contact the account about this awarded project | £5.5m | 0.134 | £265k |
| 5 |  | HMCTS Huntingdon Law Courts - Chiller Replacement - BPRN: 21 | Contact the account about this awarded project | £1.8m | 0.134 | £69k |
| 6 |  | RDC AB Replacement of Bexhill Seafront Fountain (ESPH729 JB) | Brief: identify likely bidders before the deadline | £1.5m | 0.109 | £52k |
| 7 |  | LBH21072 - Greener Homes Initiative 26/27 - Phase 14 | Create the account in the CRM and contact them about this awarded project | £571k | 0.094 | £8k |
| 8 |  | NA | Contact the account about this awarded project | £481k | 0.134 | £7k |
| 9 |  | LBH21062 - Greener Homes Initiative 26/27 - Phase 7 | Create the account in the CRM and contact them about this awarded project | £512k | 0.094 | £7k |
| 10 |  | Greener Homes Initiative 26/27 - Phase 20 | Create the account in the CRM and contact them about this awarded project | £225k | 0.094 | £6k |

## 6. Impact if the lists are worked (one notice window)

These are expected values from scored items, not a forecast. 'Expected value of materials packages' is the expected value of the materials packages if each item is pursued, using the synthetic win rates; real figures need the supplier's own win history.

| Result | Cautious | Central | Optimistic |
|---|---|---|---|
| Priority items worked | 528.9 | 881.5 | 1,234.1 |
| New pipeline (items not already covered by the CRM) | £818.6m | £1,873.3m | £3,335.8m |
| Expected value of materials packages | £101.8m | £233.7m | £417.1m |
| Rep FTE needed to work them | 11.5 | 14.3 | 13.4 |
| Rep FTE freed by closing stale opportunities | 8.4 | 13.1 | 22.4 |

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
