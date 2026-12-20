# Data-quality report

Generated 2026-12-20 03:14 UTC by `python -m atlas.report.data_quality`. Notice window: 2026-09-01 to 2026-12-01.

> Sections 1–3 describe **real public data**. Sections 4–5 use the **synthetic CRM** of *Fernbrook Building Products (fictional)*; those numbers come from generated data and describe no real company.

## 1. Public notices

Fetched 30,152 Find a Tender releases and 9,552 Contracts Finder releases; 2,242 and 1,052 carried a construction (CPV 45) code. After rolling releases up to one row per procurement and dropping 12 Contracts Finder copies of Find a Tender notices:

| Source | Stage | Regime | Projects | With a value |
|---|---|---|---|---|
| fts | tender | procurement_act_2023 | 1,026 | 96.7% |
| cf | award | contracts_finder | 901 | 97.6% |
| fts | planning | procurement_act_2023 | 353 | 73.1% |
| fts | award | pcr_2015 | 263 | 92.8% |
| fts | tender | pcr_2015 | 84 | 67.9% |
| cf | tender | contracts_finder | 64 | 93.8% |
| cf | planning | contracts_finder | 28 | 96.4% |
| fts | planning | pcr_2015 | 21 | 52.4% |
| fts | tender | other | 1 | 0.0% |

Where each project's region came from:

| Region source | Projects |
|---|---|
| notice_region | 1,789 |
| buyer_postcode | 769 |
| delivery_postcode | 191 |
| unknown | 4 |

## 2. Who won the work: matching suppliers to Companies House

1,564 award–supplier rows. 30.2% of them carry a Companies House number. The rest have only a name and sometimes an address.

| Method | Band | Rows |
|---|---|---|
| name_postcode | auto | 545 |
| companies_house_id | auto | 463 |
| none | no_match | 318 |
| name_postcode | review | 238 |

**How accurate is the name matching?** I took every supplier that *does* carry a Companies House number found in the register, hid the number, and matched on name and postcode alone:

| Band | Suppliers | Same company as the id | Precision |
|---|---|---|---|
| auto | 407 | 404 | 99.3% |
| no_match | 7 | – | – |
| review | 49 | 35 | 71.4% |

Auto-linked and correct: 404 of 463 (87.3%). Two caveats. Suppliers that publish an id may have cleaner names than those that don't, so real-world accuracy on the rest is probably lower. And the id itself is sometimes the parent company rather than the named subsidiary, so a few 'errors' are arguably label noise.

**Framework values.** Many awards list several suppliers against one framework ceiling. Giving each supplier the full value would multiply it, so value is only credited when one supplier holds the award. Rows whose 'supplier' is a sentence such as "This contract was awarded to 34 suppliers" are marked placeholder, and single values of £1bn or more are held out as suspect (one call-off in this window carried a £200bn framework ceiling):

| Value basis | Award–supplier rows | Projects |
|---|---|---|
| award | 781 | 761 |
| shared | 550 | 46 |
| project | 197 | 197 |
| suspect | 27 | 7 |
| placeholder | 6 | 5 |
| missing | 3 | 3 |

Award notices were published a median of 29 days after the award date (90th percentile 210 days).

## 3. Buyer data health

279 buyers with at least 3 notices. Median health score 0.91. 6.8% published a value on fewer than half their notices. Across their awards, 36.5% of suppliers carried a Companies House number on average.

Tenders whose deadline passed more than 365 days before the as-of date (2026-12-01) with no award seen: 1 of 1058 with a deadline. **This window is only three months, so the overdue-award check needs the full history to mean anything.**

Lowest scores among buyers with 10+ notices (score = mean of share with a value, share with a resolvable region, share of suppliers with an id). This measures what was published in this window, not how well a buyer runs its procurement:

| Buyer | Notices | With value | Located | Supplier ids | Score |
|---|---|---|---|---|---|
| Central Bedfordshire Council | 21 | 0.48 | 1.0 | 0.16 | 0.545 |
| Procurement for Housing Ltd (t/a PfH Scotland) | 11 | 0.27 | 0.82 |  | 0.545 |
| TEC Partnership | 10 | 0.9 | 1.0 | 0.0 | 0.633 |
| Hull City Council | 14 | 0.93 | 1.0 | 0.0 | 0.643 |
| Leicester City Council | 20 | 0.95 | 1.0 | 0.0 | 0.65 |
| East Riding of Yorkshire Council | 25 | 0.96 | 1.0 | 0.0 | 0.653 |
| Environment Agency | 60 | 0.98 | 1.0 | 0.0 | 0.661 |
| Betsi Cadwaladr University Health Board | 24 | 1.0 | 1.0 | 0.0 | 0.667 |

## 4. Synthetic CRM: what's wrong with it

9,508 account records. Missing postcode: 15.9%. No owner rep: 5.3%. No match in the register: 2.0%. Records in a duplicate group (two or more records resolving to the same company): 1,043; the generator planted 508 extra copies. Open opportunities: 10,356, of which 1,322 haven't been updated in 180+ days. Opportunities with no value: 3,335.

Matching against the generator's answer key:

| Band | Records | Correct company | Linked but fictional |
|---|---|---|---|
| auto | 8,719 | 8,659 | 59 |
| no_match | 189 | – | 0 |
| review | 600 | 397 | 166 |

'Linked but fictional' are invented local traders that happen to share a name with a real company, the kind of false link a person should review.

## 5. Coverage gap: market winners missing from the CRM

585 companies were auto-linked as winners of public construction work in the window. 240 (41.0%) are in the synthetic CRM; 345 are not. The missing ones account for £4,934.8m of £6,551.5m awarded value. Of 937 winning awards, 216 are shared (framework or multi-supplier) and 3 have no value, so neither counts towards these totals.

**This share is set by the generator** (`award_winner_share_in_crm = 0.45` for winners it could identify). So it shows the method working, not a finding about any real supplier. With a real customer list the same query gives the real gap.

| Region | Winners | In CRM | Value not covered |
|---|---|---|---|
| East of England | 56 | 26 | £1,984.1m |
| North West | 58 | 21 | £1,240.5m |
| London | 67 | 32 | £1,193.3m |
| East Midlands | 57 | 21 | £145.6m |
| North East | 20 | 7 | £109.7m |
| None | 17 | 0 | £75.3m |
| Scotland | 46 | 19 | £45.0m |
| Yorkshire and The Humber | 57 | 24 | £37.5m |
| Wales | 49 | 17 | £32.0m |
| South West | 51 | 27 | £29.9m |
| South East | 56 | 23 | £26.7m |
| West Midlands | 51 | 23 | £15.1m |

Largest winners not in the CRM (real companies, real awards; their absence is from the synthetic CRM):

| Company | Region | Awards | Awarded value |
|---|---|---|---|
| SKANSKA CONSTRUCTION UK LIMITED | East of England | 1 | £1,608,000,000 |
| KIER CONSTRUCTION LIMITED | North West | 3 | £1,199,280,796 |
| DRAGADOS UK LIMITED | London | 1 | £837,600,000 |
| MUSE PLACES LIMITED | London | 2 | £300,547,963 |
| WILLMOTT DIXON CONSTRUCTION LIMITED | East of England | 3 | £294,249,467 |
| LAGAN CONSTRUCTION LIMITED |  | 1 | £53,315,516 |
| EQUANS REGENERATION LIMITED | North East | 2 | £52,237,065 |
| VINCI BUILDING LIMITED | East of England | 1 | £51,798,884 |
| WINVIC CONSTRUCTION LIMITED | East Midlands | 1 | £43,747,576 |
| RE:GEN NORTH EAST LIMITED | North East | 4 | £40,301,551 |
