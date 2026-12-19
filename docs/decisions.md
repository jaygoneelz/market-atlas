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
