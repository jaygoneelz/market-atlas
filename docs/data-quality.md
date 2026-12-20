# Data-quality report

Generated 2026-12-20 01:45 UTC by `python -m atlas.report.data_quality`. Notice window: 2026-09-01 to 2026-12-01.

> Sections 1–3 describe **real public data**. Sections 4–5 use the **synthetic CRM** of *Fernbrook Building Products (fictional)*; those numbers come from generated data and describe no real company.

## 1. Public notices

Fetched 30,152 Find a Tender releases and 7,905 Contracts Finder releases; 2,242 and 907 carried a construction (CPV 45) code. After rolling releases up to one row per procurement and dropping 9 Contracts Finder copies of Find a Tender notices:

| Source | Stage | Regime | Projects | With a value |
|---|---|---|---|---|
| fts | tender | procurement_act_2023 | 1,026 | 96.7% |
| cf | award | contracts_finder | 790 | 98.0% |
| fts | planning | procurement_act_2023 | 353 | 73.1% |
| fts | award | pcr_2015 | 263 | 92.8% |
| fts | tender | pcr_2015 | 84 | 67.9% |
| cf | tender | contracts_finder | 55 | 92.7% |
| fts | planning | pcr_2015 | 21 | 52.4% |
| cf | planning | contracts_finder | 9 | 100.0% |
| fts | tender | other | 1 | 0.0% |

Where each project's region came from:

| Region source | Projects |
|---|---|
| notice_region | 1,722 |
| buyer_postcode | 737 |
| delivery_postcode | 148 |
| unknown | 4 |

## 2. Who won the work: matching suppliers to Companies House

1,444 award–supplier rows. 30.4% of them carry a Companies House number. The rest have only a name and sometimes an address.

| Method | Band | Rows |
|---|---|---|
| name_postcode | auto | 489 |
| companies_house_id | auto | 431 |
| none | no_match | 304 |
| name_postcode | review | 220 |

**How accurate is the name matching?** I took every supplier that *does* carry a Companies House number found in the register, hid the number, and matched on name and postcode alone:

| Band | Suppliers | Same company as the id | Precision |
|---|---|---|---|
| auto | 385 | 382 | 99.2% |
| no_match | 6 | – | – |
| review | 40 | 27 | 67.5% |

Auto-linked and correct: 382 of 431 (88.6%). Two caveats. Suppliers that publish an id may have cleaner names than those that don't, so real-world accuracy on the rest is probably lower. And the id itself is sometimes the parent company rather than the named subsidiary, so a few 'errors' are arguably label noise.

**Framework values.** Many awards list several suppliers against one framework ceiling. Giving each supplier the full value would multiply it, so value is only credited when one supplier holds the award. Rows whose 'supplier' is a sentence such as "This contract was awarded to 34 suppliers" are marked placeholder, and single values of £1bn or more are held out as suspect (one call-off in this window carried a £200bn framework ceiling):

| Value basis | Award–supplier rows | Projects |
|---|---|---|
| award | 669 | 653 |
| shared | 542 | 43 |
| project | 197 | 197 |
| suspect | 27 | 7 |
| placeholder | 6 | 5 |
| missing | 3 | 3 |

Award notices were published a median of 29 days after the award date (90th percentile 216 days).

## 3. Buyer data health

268 buyers with at least 3 notices. Median health score 0.93. 7.1% published a value on fewer than half their notices. Across their awards, 38.2% of suppliers carried a Companies House number on average.

Tenders whose deadline passed more than 365 days before the as-of date (2026-12-01) with no award seen: 1 of 1049 with a deadline. **This window is only three months, so the overdue-award check needs the full history to mean anything.**

Lowest scores among buyers with 10+ notices (score = mean of share with a value, share with a resolvable region, share of suppliers with an id). This measures what was published in this window, not how well a buyer runs its procurement:

| Buyer | Notices | With value | Located | Supplier ids | Score |
|---|---|---|---|---|---|
| Procurement for Housing Ltd (t/a PfH Scotland) | 11 | 0.27 | 0.82 |  | 0.545 |
| Central Bedfordshire Council | 17 | 0.47 | 1.0 | 0.2 | 0.557 |
| Hull City Council | 11 | 0.91 | 1.0 | 0.0 | 0.636 |
| Leicester City Council | 20 | 0.95 | 1.0 | 0.0 | 0.65 |
| East Riding of Yorkshire Council | 25 | 0.96 | 1.0 | 0.0 | 0.653 |
| Environment Agency | 56 | 0.98 | 1.0 | 0.0 | 0.661 |
| Betsi Cadwaladr University Health Board  | 24 | 1.0 | 1.0 | 0.0 | 0.667 |
| Derbyshire County Council | 48 | 1.0 | 1.0 | 0.0 | 0.667 |

## 4. Synthetic CRM: what's wrong with it

9,510 account records. Missing postcode: 15.7%. No owner rep: 5.4%. No match in the register: 2.0%. Records in a duplicate group (two or more records resolving to the same company): 1,059; the generator planted 510 extra copies. Open opportunities: 10,369, of which 1,331 haven't been updated in 180+ days. Opportunities with no value: 3,299.

Matching against the generator's answer key:

| Band | Records | Correct company | Linked but fictional |
|---|---|---|---|
| auto | 8,659 | 8,608 | 51 |
| no_match | 189 | – | 0 |
| review | 662 | 449 | 180 |

'Linked but fictional' are invented local traders that happen to share a name with a real company, the kind of false link a person should review.

## 5. Coverage gap: market winners missing from the CRM

539 companies were auto-linked as winners of public construction work in the window. 221 (41.0%) are in the synthetic CRM; 318 are not. The missing ones account for £3,288.3m of £6,327.4m awarded value. Of 849 winning awards, 211 are shared (framework or multi-supplier) and 3 have no value, so neither counts towards these totals.

**This share is set by the generator** (`award_winner_share_in_crm = 0.45` for winners it could identify). So it shows the method working, not a finding about any real supplier. With a real customer list the same query gives the real gap.

| Region | Winners | In CRM | Value not covered |
|---|---|---|---|
| East of England | 54 | 17 | £2,038.0m |
| London | 60 | 31 | £871.2m |
| East Midlands | 53 | 21 | £97.7m |
| North East | 18 | 6 | £62.8m |
| Yorkshire and The Humber | 51 | 24 | £50.6m |
| South East | 51 | 18 | £39.1m |
| Scotland | 46 | 21 | £33.7m |
| South West | 51 | 20 | £26.1m |
| North West | 51 | 23 | £23.7m |
| None | 16 | 0 | £21.8m |
| Wales | 48 | 22 | £13.4m |
| West Midlands | 40 | 18 | £10.2m |

Largest winners not in the CRM (real companies, real awards; their absence is from the synthetic CRM):

| Company | Region | Awards | Awarded value |
|---|---|---|---|
| SKANSKA CONSTRUCTION UK LIMITED | East of England | 1 | £1,608,000,000 |
| GALLIFORD TRY CONSTRUCTION LIMITED | London | 5 | £497,553,228 |
| MUSE PLACES LIMITED | London | 2 | £300,547,963 |
| WILLMOTT DIXON CONSTRUCTION LIMITED | East of England | 3 | £294,249,467 |
| EQUANS REGENERATION LIMITED | North East | 2 | £52,237,065 |
| VINCI BUILDING LIMITED | East of England | 1 | £51,798,884 |
| WINVIC CONSTRUCTION LIMITED | East Midlands | 1 | £43,747,576 |
| BUGLER DEVELOPMENTS LIMITED | East of England | 1 | £27,393,848 |
| BELL GROUP LTD | Scotland | 8 | £23,891,369 |
| OVERBURY PLC | London | 3 | £22,416,310 |
