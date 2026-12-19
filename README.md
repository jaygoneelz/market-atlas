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

The sample run writes `data/work/sample/data-quality.md`. The full run writes [docs/data-quality.md](docs/data-quality.md).

## Layout

`atlas/ingest` fetches. `atlas/spark` cleans and matches in PySpark. `atlas/synth` generates the synthetic CRM.
`dbt/` builds the DuckDB models and runs the data tests. `atlas/report` writes the data-quality report.
Design notes are in [docs/](docs/).
