"""Write docs/decision-pack.md: scores, must-win list, territories, rep lists and impact, each number beside its assumption."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from atlas.geo import ITL1
from atlas.report.data_quality import pct, table


LABELS = {
    "items_worked": "Priority items worked",
    "new_pipeline_gbp": "New pipeline (items not already covered by the CRM)",
    "expected_revenue_gbp": "Expected value of materials packages",
    "fte_needed": "Rep FTE needed to work them",
    "fte_freed_by_closing_stale": "Rep FTE freed by closing stale opportunities",
}


def money(v) -> str:
    if v is None:
        return "–"
    return f"£{v / 1e6:,.1f}m" if abs(v) >= 1e6 else f"£{v / 1e3:,.0f}k"


def build(db: Path, manifest: Path) -> str:
    c = duckdb.connect(str(db), read_only=True)
    q = lambda sql: c.execute(sql).fetchall()
    one = lambda sql: c.execute(sql).fetchone()
    window = json.loads(manifest.read_text())["window"]

    totals = one("""select count(*), sum(score), sum(market_potential_gbp), sum((value_status='estimated')::int),
                           sum(is_framework::int), sum(value_check::int) from fct_opportunity_scores""")
    by_kind = q("""select kind, count(*), sum(market_potential_gbp), sum(score), avg(p_win)
                   from fct_opportunity_scores group by 1 order by 1""")
    mw = q("""select rank, left(title, 70), kind, buyer_name, coalesce(a.name, '–'), best_product_line, value_gbp, value_status,
                     is_framework, value_check, round(p_win, 3), relevance, score
              from mart_must_win m left join dim_accounts a using (company_number) order by rank""")
    mw_tot = one("select count(*), sum(score) from mart_must_win")
    rel = one("select avg(generic_cpv::int), avg(cpv_text_mismatch::int) from int_project_relevance")
    rates = q("select tier, wins, closed, win_rate from int_win_rates order by win_rate")
    accounts = q("""select rank, name, itl1, in_crm, awarded_opportunities, value_gbp, score
                    from mart_account_scores order by rank limit 15""")
    terr = q("""select r.territory_id, r.current_reps, r.proposed_reps, r.market_potential_gbp,
                       r.market_potential_gbp / r.current_reps, r.market_potential_gbp / r.proposed_reps
                from decide_territory_rebalance r order by r.market_potential_gbp / r.current_reps desc""")
    summary = {m: (b, a) for m, b, a in q("select * from decide_rebalance_summary")}
    unassigned = one("""select count(*), sum(market_potential_gbp) from fct_opportunity_scores
                        where opp_key not in (select opp_key from mart_opportunity_territory)""")
    example_rep = one("""select rep_id from mart_rep_priorities group by 1 order by sum(score) desc, 1 limit 1""")[0]
    rep_list = q(f"""select priority, must_win, left(title, 60), action, value_gbp, round(p_win, 3), score
                     from mart_rep_priorities where rep_id = '{example_rep}' order by priority""")
    rep_cov = one("select count(distinct rep_id), count(*), sum(must_win::int) from mart_rep_priorities")
    impact = q("select metric, cautious, central, optimistic from decide_impact")
    impact_a = q("select name, cautious, central, optimistic, unit, reason from decide_impact_assumptions")
    seeds = q("select name, value, unit, reason from assumptions order by name")
    shares = q("select cpv_prefix, label, materials_share, reason from cpv_materials_share order by cpv_prefix")

    L = ["# Decision pack",
         f"\nGenerated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC by `python -m atlas.report.decision_pack`. "
         f"Opportunities come from public notices updated {window[0][:10]} to {window[1][:10]}.",
         "\n> Project values, buyers, winners and locations are **real public data**. Win rates, CRM coverage, reps, "
         "territories and anything priced in revenue come from the **synthetic CRM** of the fictional supplier and describe "
         "no real company. Every assumption is listed in section 7 next to its value.",
         "\n## 1. How each opportunity is scored",
         "\n```\nscore = potential_gbp × p_win × relevance\npotential_gbp = value × materials_share[CPV group]   "
         "(framework/DPS values × framework_value_factor)\np_win = smoothed win rate for the account's CRM relationship tier"
         "\n        × not_in_crm_factor if the winner isn't in the CRM, or base rate × tender_stage_factor for tenders not yet awarded"
         "\n        capped at p_win_cap\nrelevance = best product-line weight from the most specific CPV code, or from keywords "
         "in the notice text\n```\nThe product line shown is the one with that best weight. When lines tie (common for "
         "general building codes) and the notice text doesn't break the tie, it shows `several` rather than picking one.",
         f"\n{totals[0]:,} opportunities scored: awards won by a known company plus tenders not yet awarded. Their combined market "
         f"potential is {money(totals[2])}. {totals[3]:,} use an estimated value (missing, shared or suspect in the notice); "
         f"{totals[4]:,} are frameworks or DPS; {totals[5]:,} have a published value of £100m or more.\n",
         table([(k, f"{n:,}", money(p), money(s), f"{w:.3f}") for k, n, p, s, w in by_kind],
               ["Kind", "Opportunities", "Market potential", "Score", "Mean p_win"]),
         f"\nCPV codes on their own were often not enough: {pct(rel[0])} of projects carry only a generic construction "
         f"code, and in {pct(rel[1])} the notice text names product lines that the specific CPV codes don't cover.",
         "\nWin rates by relationship tier (synthetic CRM, Beta(2,8) prior):\n",
         table([(t, f"{w:,}", f"{n:,}", f"{r:.3f}") for t, w, n, r in rates], ["Tier", "Won", "Closed", "Win rate"]),
         "\n## 2. Must-win list",
         f"\nThe smallest set holding half of the total score: **{mw_tot[0]} opportunities ({pct(mw_tot[0] / totals[0])} of "
         f"all) hold {pct(mw_tot[1] / totals[1])} of the score**. Public construction value is very concentrated, so a short "
         "list carries most of the potential. 'Confirm scope' marks a published value of £100m or more: several of these "
         "look like programme or framework ceilings rather than one contract, so a person should confirm before acting.\n",
         table([(r, t, k, b, a, pl, money(v), vs + (" · framework" if fw else ""), "confirm scope" if vc else "", p, rl, money(s))
                for r, t, k, b, a, pl, v, vs, fw, vc, p, rl, s in mw],
               ["#", "Project", "Kind", "Buyer", "Winner", "Product line", "Value used", "Value basis", "Value", "p_win",
                "Relevance", "Score"]),
         "\n## 3. Accounts with the most awarded potential\n",
         table([(r, n, ITL1.get(i, i), "yes" if crm else "**no**", o, money(v), money(s)) for r, n, i, crm, o, v, s in accounts],
               ["#", "Company", "Registered office region", "In CRM", "Awards", "Value", "Score"]),
         "\n## 4. Territories: potential per rep and a rebalance on the same headcount",
         f"\nMarket potential (value × materials share × relevance, real data) set against synthetic headcount. "
         f"{unassigned[0]} opportunities ({money(unassigned[1])}) have no postcode or region and are left unassigned.",
         f"\nPotential per rep varies **{summary['max_min_potential_per_rep'][0]:.0f}× between the best- and worst-served "
         f"territories** (Gini {summary['gini_potential_per_rep'][0]:.2f}). Moving {summary['reps_moved'][1]:.0f} of 300 reps "
         f"brings that to {summary['max_min_potential_per_rep'][1]:.0f}× (Gini {summary['gini_potential_per_rep'][1]:.2f}). "
         "The move keeps headcount at 300, keeps at least 2 reps per territory, and changes no team by more than half, so "
         "it is a first step, not the end state.",
         "\n**Limitation:** three months of public-sector notices is a thin base for moving people. One large framework can "
         "swing a territory. I would want at least 12 months, plus private-sector project data, before acting on this.\n",
         table([(t, cur, prop, f"{prop - cur:+d}", money(p), money(a), money(b)) for t, cur, prop, p, a, b in terr],
               ["Territory", "Reps now", "Proposed", "Change", "Potential", "Per rep now", "Per rep proposed"]),
         "\n## 5. Weekly priority lists",
         f"\n{rep_cov[0]} reps get a list (up to 10 items; {rep_cov[1]:,} items in total, {rep_cov[2]} must-win). An account's "
         "CRM owner gets its items wherever the work is (accounts stay with their owner); everything else rotates across the "
         "reps of the territory that holds most of its potential.",
         f"\nExample, rep {example_rep}:\n",
         table([(p, "yes" if m else "", t, a, money(v), pw, money(s)) for p, m, t, a, v, pw, s in rep_list],
               ["#", "Must-win", "Item", "Action", "Value", "p_win", "Score"]),
         "\n## 6. Impact if the lists are worked (one notice window)",
         "\nThese are expected values from scored items, not a forecast. 'Expected value of materials packages' is the expected value of the "
         "materials packages if each item is pursued, using the synthetic win rates; real figures need the supplier's "
         "own win history.\n",
         table([(LABELS.get(m, m), *(money(v) if m.endswith("gbp") else f"{v:,.1f}" for v in (lo, ce, hi)))
                for m, lo, ce, hi in impact], ["Result", "Cautious", "Central", "Optimistic"]),
         "\nAssumptions behind each case:\n",
         table([(n, lo, ce, hi, u, r) for n, lo, ce, hi, u, r in impact_a],
               ["Assumption", "Cautious", "Central", "Optimistic", "Unit", "Why"]),
         "\n## 7. All scoring assumptions\n",
         table([(n, v, u, r) for n, v, u, r in seeds], ["Name", "Value", "Unit", "Why"]),
         "\nMaterials share by CPV group. I found no public per-trade figure (the ONS construction output price indices "
         "weight materials inside each project type but don't publish the shares), so these are my assumptions. The "
         "simulation shifts all of them by ±10 points.\n",
         table(shares, ["CPV prefix", "Group", "Materials share", "Why"]),
         "\nProduct-line relevance weights by CPV prefix and the text keywords are in `dbt/seeds/`.",
         ]
    return "\n".join(L) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="data/work/full/atlas.duckdb")
    p.add_argument("--manifest", default="data/raw/notices/manifest.json")
    p.add_argument("--out", default="docs/decision-pack.md")
    args = p.parse_args(argv)
    Path(args.out).write_text(build(Path(args.db), Path(args.manifest)))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
