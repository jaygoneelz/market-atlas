"""Write docs/data-quality.md from the built DuckDB database. Every number here is queried, none typed."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from atlas.geo import ITL1


def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def ratio(a, b):
    return None if not b else a / b


def table(rows, headers) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def build(db: Path, manifest: Path, crm_settings: Path) -> str:
    c = duckdb.connect(str(db), read_only=True)
    q = lambda sql: c.execute(sql).fetchall()
    one = lambda sql: c.execute(sql).fetchone()
    m = json.loads(manifest.read_text())
    as_of = m["window"][1][:10]
    s = json.loads(crm_settings.read_text())

    fetched = {}
    for src in m["sources"]:
        f = fetched.setdefault(src["source"], [0, 0])
        f[0] += src["releases"]
        f[1] += src["kept"]

    projects = q("""select source, stage, regime, count(*), avg((value_status='reported')::int)
                    from int_projects where duplicate_of is null group by all order by 4 desc""")
    dupes = one("select count(*) from int_projects where duplicate_of is not null")[0]
    located = q("select itl1_source, count(*) from int_projects group by 1 order by 2 desc")
    sup = one("""select count(*), avg(supplier_has_id::int),
                        avg((band='auto')::int), avg((band='review')::int), avg((band='no_match')::int)
                 from fct_awards""")
    by_method = q("select coalesce(match_method, 'none'), band, count(*) from fct_awards group by all order by 3 desc")
    ev = q("""select band, count(*), sum((predicted = coh_number)::int) from stg_match_eval group by 1 order by 1""")
    ev_total = one("select count(*), sum((band='auto' and predicted=coh_number)::int) from stg_match_eval")
    lag = one("select median(publication_lag_days), quantile_cont(publication_lag_days, 0.9) from fct_awards where publication_lag_days >= 0")

    health = one("""select count(*), median(data_health_score), avg((share_with_value < 0.5)::int),
                           avg(share_suppliers_with_id) from mart_buyer_data_health where notices >= 3""")
    worst = q("""select buyer_name, notices, round(share_with_value,2), round(share_located,2),
                        round(share_suppliers_with_id,2), data_health_score
                 from mart_buyer_data_health where notices >= 10 order by data_health_score, buyer_name limit 8""")
    overdue = one("select sum(tenders_overdue_award), sum(tenders_with_deadline) from mart_buyer_data_health")

    crm = one("""select count(*), avg(missing_postcode::int), avg(missing_owner::int), avg(no_register_match::int),
                        sum(duplicate_company::int), sum(open_opps), sum(stale_open_opps), sum(opps_missing_value)
                 from mart_crm_quality""")
    crm_eval = q("""select a.band, count(*), sum((a.company_number = t.company_number)::int),
                           sum((t.company_number is null and a.company_number is not null)::int)
                    from stg_crm_accounts a join stg_crm_truth t using (crm_account_id) group by 1 order by 1""")
    planted_dupes = one("select count(*) from stg_crm_truth where duplicate_of is not null")[0]
    found_dupe_records = one("select count(*) from mart_crm_quality where duplicate_company")[0]

    cov = one("""select count(*), sum(in_crm::int), sum(awarded_value_gbp) filter (where not in_crm),
                        sum(awarded_value_gbp) from dim_accounts where awards > 0""")
    cov_region = q("""select itl1, count(*), sum(in_crm::int), sum(awarded_value_gbp) filter (where not in_crm)
                      from dim_accounts where awards > 0 group by 1 order by 4 desc nulls last""")
    top_missing = q("""select name, itl1, awards, round(awarded_value_gbp) from dim_accounts
                       where awards > 0 and not in_crm and awarded_value_gbp is not null
                       order by awarded_value_gbp desc limit 10""")
    no_value_awards = one("select sum(awards_without_value), sum(shared_awards), sum(awards) from dim_accounts where awards > 0")
    suspects = q("select supplier_name, title, award_value from fct_awards where value_basis = 'suspect' order by award_value desc limit 5")
    basis = q("select value_basis, count(*), count(distinct ocid) from fct_awards group by 1 order by 2 desc")

    L = []
    L.append("# Data-quality report")
    L.append(f"\nGenerated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m atlas.report.data_quality`. "
             f"Notice window: {m['window'][0][:10]} to {m['window'][1][:10]}.")
    L.append("\n> Sections 1–3 describe **real public data**. Sections 4–5 use the **synthetic CRM** of "
             f"*{s['supplier']}*; those numbers come from generated data and describe no real company.")

    L.append("\n## 1. Public notices")
    L.append(f"\nFetched {fetched.get('fts', [0])[0]:,} Find a Tender releases and {fetched.get('cf', [0])[0]:,} Contracts Finder "
             f"releases; {fetched.get('fts', [0, 0])[1]:,} and {fetched.get('cf', [0, 0])[1]:,} carried a construction (CPV 45) code. "
             f"After rolling releases up to one row per procurement and dropping {dupes} Contracts Finder copies of Find a Tender "
             "notices:\n")
    L.append(table([(a, b, r, f"{n:,}", pct(v)) for a, b, r, n, v in projects],
                   ["Source", "Stage", "Regime", "Projects", "With a value"]))
    L.append("\nWhere each project's region came from:\n")
    L.append(table([(a, f"{n:,}") for a, n in located], ["Region source", "Projects"]))

    L.append("\n## 2. Who won the work: matching suppliers to Companies House")
    L.append(f"\n{sup[0]:,} award–supplier rows. {pct(sup[1])} of them carry a Companies House number. "
             "The rest have only a name and sometimes an address.\n")
    L.append(table([(a, b, f"{n:,}") for a, b, n in by_method], ["Method", "Band", "Rows"]))
    L.append("\n**How accurate is the name matching?** I took every supplier that *does* carry a Companies House number "
             "found in the register, hid the number, and matched on name and postcode alone:\n")
    L.append(table([(b, n, "–" if k is None else k, "–" if k is None else pct(ratio(k, n))) for b, n, k in ev],
                   ["Band", "Suppliers", "Same company as the id", "Precision"]))
    L.append(f"\nAuto-linked and correct: {ev_total[1]} of {ev_total[0]} ({pct(ratio(ev_total[1], ev_total[0]))}). "
             "Two caveats. Suppliers that publish an id may have cleaner names than those that don't, so real-world "
             "accuracy on the rest is probably lower. And the id itself is sometimes the parent company rather than the "
             "named subsidiary, so a few 'errors' are arguably label noise.")
    L.append("\n**Framework values.** Many awards list several suppliers against one framework ceiling. Giving each "
             "supplier the full value would multiply it, so value is only credited when one supplier holds the award. "
             "Rows whose 'supplier' is a sentence such as \"This contract was awarded to 34 suppliers\" are marked placeholder, "
             "and single values of £1bn or more are held out as suspect (one call-off in this window carried a £200bn "
             "framework ceiling):\n")
    L.append(table([(b, f"{n:,}", f"{k:,}") for b, n, k in basis], ["Value basis", "Award–supplier rows", "Projects"]))
    if lag[0] is not None:
        L.append(f"\nAward notices were published a median of {lag[0]:.0f} days after the award date "
                 f"(90th percentile {lag[1]:.0f} days).")

    L.append("\n## 3. Buyer data health")
    L.append(f"\n{health[0]} buyers with at least 3 notices. Median health score {health[1]:.2f}. "
             f"{pct(health[2])} published a value on fewer than half their notices. "
             f"Across their awards, {pct(health[3])} of suppliers carried a Companies House number on average.")
    L.append(f"\nTenders whose deadline passed more than 365 days before the as-of date ({as_of}) "
             f"with no award seen: {overdue[0]} of {overdue[1]} with a deadline. **This window is only three months, "
             "so the overdue-award check needs the full history to mean anything.**")
    L.append("\nLowest scores among buyers with 10+ notices (score = mean of share with a value, share with a "
             "resolvable region, share of suppliers with an id). This measures what was published in this window, not how "
             "well a buyer runs its procurement:\n")
    L.append(table(worst, ["Buyer", "Notices", "With value", "Located", "Supplier ids", "Score"]))

    L.append("\n## 4. Synthetic CRM: what's wrong with it")
    L.append(f"\n{crm[0]:,} account records. Missing postcode: {pct(crm[1])}. No owner rep: {pct(crm[2])}. "
             f"No match in the register: {pct(crm[3])}. Records in a duplicate group (two or more records "
             f"resolving to the same company): {crm[4]:,}; the generator planted {planted_dupes:,} extra copies. Open opportunities: {crm[5]:,}, "
             f"of which {crm[6]:,} haven't been updated in 180+ days. Opportunities with no value: {crm[7]:,}.")
    L.append("\nMatching against the generator's answer key:\n")
    L.append(table([(b, f"{n:,}", f"{k:,}" if k is not None else "–", f"{f:,}") for b, n, k, f in crm_eval],
                   ["Band", "Records", "Correct company", "Linked but fictional"]))
    L.append("\n'Linked but fictional' are invented local traders that happen to share a name with a real company, "
             "the kind of false link a person should review.")

    L.append("\n## 5. Coverage gap: market winners missing from the CRM")
    L.append(f"\n{cov[0]:,} companies were auto-linked as winners of public construction work in the window. "
             f"{cov[1]:,} ({pct(ratio(cov[1], cov[0]))}) are in the synthetic CRM; {cov[0] - cov[1]:,} are not. "
             f"The missing ones account for £{(cov[2] or 0) / 1e6:,.1f}m of £{(cov[3] or 0) / 1e6:,.1f}m awarded value. "
             f"Of {no_value_awards[2]} winning awards, {no_value_awards[1]} are shared (framework or multi-supplier) and "
             f"{no_value_awards[0]} have no value, so neither counts towards these totals.")
    L.append(f"\n**This share is set by the generator** (`award_winner_share_in_crm = {s['award_winner_share_in_crm']}` for "
             "winners it could identify). So it shows the method working, not a finding about any real supplier. With a "
             "real customer list the same query gives the real gap.\n")
    L.append(table([(f"{ITL1.get(r, r)}", n, k, f"£{(v or 0) / 1e6:,.1f}m") for r, n, k, v in cov_region],
                   ["Region", "Winners", "In CRM", "Value not covered"]))
    L.append("\nLargest winners not in the CRM (real companies, real awards; their absence is from the synthetic CRM):\n")
    L.append(table([(a, ITL1.get(b, b), n, f"£{v:,.0f}") for a, b, n, v in top_missing],
                   ["Company", "Region", "Awards", "Awarded value"]))
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="data/work/atlas.duckdb")
    p.add_argument("--manifest", default="data/raw/notices/manifest.json")
    p.add_argument("--crm-settings", default="data/work/crm/settings.json")
    p.add_argument("--out", default="docs/data-quality.md")
    args = p.parse_args(argv)
    Path(args.out).write_text(build(Path(args.db), Path(args.manifest), Path(args.crm_settings)))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
