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
