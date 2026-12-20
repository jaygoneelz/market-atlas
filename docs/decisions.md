# Decision log

## 2026-12-15 — Data sources
- Using Find a Tender and Contracts Finder (OGL v3) for projects, Companies House free company data for companies, and ONS construction output for context.
- Dropped planning.data.gov.uk planning applications: the dataset had 0 entities when I checked.
- Not using the Planning London Datahub: the API works, but no licence is stated. I'll revisit if the GLA confirms open terms.
- Contact names, emails and phones in tender notices are dropped at ingestion. Every contact in the project is a generated person.

## 2026-12-15 — Testing approach
- dbt tests for data quality, next to the SQL they guard, plus pytest for Python logic. I chose this over Great Expectations to keep the framework count down.

## 2026-12-15 — Agent scope
- Version 1 is rules-based with templated text: free to run, deterministic, testable. It proposes and never sends. Every proposal needs a person's approve or reject, and each decision is logged.

## 2026-12-19 — Phase 1 findings that changed the code
- **Contracts Finder lost every CPV code** in my first pass. Spark's `flatten()` returns NULL if any inner array is NULL, and CF items have no `additionalClassifications`. Fixed by coalescing each inner array to empty; caught by checking CPV coverage per source.
- **Framework values multiplied.** Multi-supplier frameworks list one ceiling value against every supplier. Crediting each supplier with it pushed three months of "awarded value" over £600bn. Value is now credited only where one supplier holds the award.
- **One call-off carried a £200bn framework ceiling.** Single values of £1bn or more are held out of totals as suspect and listed instead.
- **Placeholder suppliers.** Some notices name the supplier as a sentence, e.g. "This contract was awarded to 34 suppliers". These are flagged and excluded.
- **Companies House CSV has ragged rows** (long histories of previous names), so it's read with null padding.
- **Snapshot file names change date** more often than monthly, so the ingest reads the current name from the download page.
- **Blocking misses.** Matching on the first distinctive name token missed "Marshdales" vs "Marshdale". I added passes on exact postcode and on a 5-letter token prefix, and a prefix pass for records with no postcode (found by a unit test).
- Regions: tender notices carry NUTS/ITL codes, so territories use ITL1. Companies get a region from a postcode-district lookup built from the ONS NSPL (NI by rule; see ATTRIBUTION).

## 2026-12-19 — Phase 1 review fixes
- **Notice links were wrong.** Contracts Finder links went to "Page not found" and Find a Tender links went to raw JSON. Now: `find-tender.service.gov.uk/procurement/{ocid}` and `contractsfinder.service.gov.uk/Notice/{guid}` (the release id without its numeric suffix). Checked by opening random links in a browser; a regression test pins both formats.
- Weekly fetch windows overlap, so the same release could be read twice. Releases are now de-duplicated on (ocid, release id).
- Postcodes used by formation agents hold thousands of companies, so the same-postcode matching pass skips postcodes with more than 200. Prefix blocks are capped the same way.
- The as-of date (used for stale opportunities and overdue awards) now comes from the end of the notice window, not a fixed date.

## 2026-12-19 — Phase 2 scoring decisions
- **Relevance replaces a separate "addressable share".** One 0–1 product-fit weight is easier to explain and avoids counting the same idea twice.
- **Most specific CPV prefix wins** (45261000 "roof coverings" counts as roofing 1.0, not diluted by the generic 452 row). Notice text can raise relevance. A dbt unit test pins both.
- **Materials share is my assumption.** I couldn't find a public per-trade figure (ONS output price indices weight materials inside project types but don't publish the shares), so the simulation shifts it by ±10 points.
- **A data test caught 476 projects with no materials share.** Their first CPV code was a services code. The lookup now uses the first construction (45) code.
- **Framework ceilings.** The first must-win list was 14 items, mostly £800–900m frameworks. Framework/DPS values now count at a quarter (stated assumption), which gives 27 items holding 51% of score. Public value is concentrated, so the list stays short.
- **"Confirm scope" flag at £100m.** A rule relative to the CPV median flagged everything at the top, so it told the reader nothing. A plain threshold is honest about what it is.
- **Rebalance caps.** Moving people on three months of public-sector data is premature; the pack says so and proposes a bounded first step (46 reps) rather than the full proportional allocation.

## 2026-12-20 — Phase 3: agent, web app, MCP server
- **The scheduled job doesn't commit.** I'm the only author on this repo, so a bot commit each morning was out. State goes to one asset on an `agent-state` release instead; the site is built from it and deployed with the Pages actions.
- **The decision log is a hash chain, not git history.** Without commits, git can't make the log tamper-evident, so each line carries the hash of the line before. The browser re-checks it.
- **The web app is static.** An Approve click is kept in that browser and shows the command (or `decide` workflow) that records it properly. A shared write path would need a server and accounts, which is out of scope for a free demo.
- **Matching in the browser is a port, tested against the Python.** The first TypeScript Jaro–Winkler disagreed with rapidfuzz (0.587 vs 0.604). rapidfuzz halves transpositions with integer division and boosts only above 0.7; with both changes the TS port agrees with the Python output on a fixture of name-normalisation cases and scored pairs.
- **A customer list never leaves the browser.** The "Your list" page reads the CSV locally and matches it against award winners; nothing is uploaded.
- **Accessibility checks found three things:** wide tables that scroll sideways weren't keyboard-focusable, a figure note sat inside a `<dl>` as a `<p>`, and a focus target used `aria-label` on a plain `<div>`. All fixed; axe (WCAG 2.1 AA) now passes on every page and on a phone width.
- **The first live run stored the fetch high-water mark without a UTC offset.** Harmless today, but it would compare badly with aware times, so it's now written with `+00:00`.
- **Ties picked a product line at random.** Two runs on the same data gave different "product line" labels, because general building codes (45000000 and similar) give several lines the same weight and `arg_max` breaks ties arbitrarily. Now the notice text breaks a tie, and if it can't, the line is shown as "several". That was 767 of 2,012 opportunities in the full window at the time (804 of 2,109 after the Contracts Finder refetch below), which says more about how coarse CPV codes are than any single guess would. Scores didn't change. Every other top-pick (territory, CRM owner, post town, buyer spelling) now has an explicit tie-breaker, and two runs of the snapshot produce identical files.

## 2026-12-20 — Handover
- **"Open tender" meant "not yet awarded".** Writing the board memo, I checked the deadlines of the 21 must-win tenders: on 1 Dec only 9 were still open, 6 had closed and were waiting for an award, and 6 gave no deadline. The app, MCP server and reports now say "not yet awarded", and the memo says which are still open. That matters for a sales team: a closed tender is a who-will-win question, not a bid.
- **The board memo is generated** from the same JSON the web app reads (`python -m atlas.report.board_memo`), and a test checks it stays two pages and quotes the snapshot's figures.
- **Contracts Finder was silently dropping notices.** Checking the first live run, it had 311 Contracts Finder construction notices for 90 days where my September–November data had 738 for a shorter overlap. Tracing the paging showed the search API stops giving a next link part-way through: after 800 or 1,300 results on long ranges, and after a single page on 5 Oct 2026. My weekly fetch had the same problem, so the Phase 1–3 data was missing about one in six Contracts Finder releases (7,905 fetched against 9,552). The fetcher now asks for one day at a time and asks again in two halves whenever a window ends on a full page with no next link; a test with a fake API that cuts off at 600 results checks nothing is lost. Find a Tender was fine (a week fetched in one go matched seven daily fetches exactly). I refetched the window and reran everything, so every figure in the README, reports and memo is from the corrected data: 2,741 projects (was 2,602), 99.3% blind match precision (was 99.2%), 29 must-win items holding 51% of score (was 27). The agent's saved state records which fetcher made it, so the next scheduled run refetches its window instead of keeping the incomplete files.
