import argparse

import duckdb

from atlas.decide import rebalance, simulate


def main(argv=None):
    p = argparse.ArgumentParser(description="Territory rebalance and impact simulation, written back into the database")
    p.add_argument("--db", default="data/work/full/atlas.duckdb")
    args = p.parse_args(argv)
    con = duckdb.connect(args.db)

    rows = con.execute("select territory_id, rep_count, market_potential_gbp from mart_territory_potential order by 1").fetchall()
    territories = [rebalance.Territory(t, int(r), float(pot)) for t, r, pot in rows]
    proposed = rebalance.allocate(territories)
    before = rebalance.spread(territories, {t.territory_id: t.reps for t in territories})
    after = rebalance.spread(territories, proposed)
    con.execute("create or replace table decide_territory_rebalance "
                "(territory_id varchar, current_reps int, proposed_reps int, market_potential_gbp double)")
    con.executemany("insert into decide_territory_rebalance values (?, ?, ?, ?)",
                    [(t.territory_id, t.reps, proposed[t.territory_id], t.potential) for t in territories])
    con.execute("create or replace table decide_rebalance_summary (metric varchar, before double, after double)")
    con.executemany("insert into decide_rebalance_summary values (?, ?, ?)", [
        ("max_min_potential_per_rep", before["max_min_ratio"], after["max_min_ratio"]),
        ("gini_potential_per_rep", before["gini"], after["gini"]),
        ("reps_moved", 0, sum(max(0, proposed[t.territory_id] - t.reps) for t in territories)),
    ])

    items = [dict(zip(["market_potential_gbp", "score", "materials_share", "newly_covered"], r)) for r in con.execute("""
        select o.market_potential_gbp, o.score, o.materials_share, (o.kind = 'tender' or not o.in_crm)
        from mart_rep_priorities p join fct_opportunity_scores o using (opp_key)
    """).fetchall()]
    stale = con.execute("select sum(stale_open_opps) from mart_crm_quality").fetchone()[0] or 0
    hours = con.execute("select avg(selling_hours_per_week) from stg_crm_reps").fetchone()[0]
    con.execute("create or replace table decide_impact (metric varchar, cautious double, central double, optimistic double)")
    results = {case: simulate.run(items, int(stale), float(hours), case) for case in ("cautious", "central", "optimistic")}
    con.executemany("insert into decide_impact values (?, ?, ?, ?)",
                    [(m, results["cautious"][m], results["central"][m], results["optimistic"][m]) for m in results["central"]])
    con.execute("create or replace table decide_impact_assumptions "
                "(name varchar, cautious double, central double, optimistic double, unit varchar, reason varchar)")
    con.executemany("insert into decide_impact_assumptions values (?, ?, ?, ?, ?, ?)",
                    [(a.name, a.cautious, a.central, a.optimistic, a.unit, a.reason) for a in simulate.ASSUMPTIONS.values()])
    print(f"rebalance: max/min {before['max_min_ratio']:.1f}x -> {after['max_min_ratio']:.1f}x; "
          f"impact central pipeline £{results['central']['new_pipeline_gbp'] / 1e6:,.1f}m")


if __name__ == "__main__":
    main()
