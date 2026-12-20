"""Write the JSON the web app and MCP server read. Every figure comes from the built database or the agent's own logs."""
import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from atlas.agent.audit import read_jsonl, verify
from atlas.agent.rules import status_of
from atlas.geo import ITL1

SYNTHETIC_NOTE = ("The CRM (supplier, reps, territories, accounts, contacts, opportunities, win rates) is synthetic. "
                  "Public notices and company records are real.")


def rows(con, sql: str) -> list[dict]:
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, (_plain(v) for v in r))) for r in cur.fetchall()]


def _plain(v):
    if isinstance(v, datetime):
        return v.isoformat(timespec="seconds")
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, float):
        # large sums are rounded to whole pounds so float summation order can't change the file between runs
        return round(v) if abs(v) >= 10_000 else round(v, 4)
    return v


def area_names(con, companies: Path) -> dict[str, str]:
    """Postcode area -> most common post town among registered companies, e.g. M -> MANCHESTER."""
    return {r["area"]: r["town"].title() for r in rows(con, f"""
        select area, first(post_town order by n desc, post_town) as town from (
            select regexp_extract(postcode, '^([A-Z]+)', 1) as area, upper(trim(post_town)) as post_town, count(*) as n
            from read_parquet('{companies}') where post_town <> '' group by 1, 2
        ) where area <> '' group by 1 order by 1
    """)}


def build(db: Path, state_dir: Path, companies: Path, manifest: dict, status: dict, out: Path,
          now: datetime | None = None) -> dict:
    con = duckdb.connect(str(db), read_only=True)
    now = now or datetime.now(timezone.utc)
    out.mkdir(parents=True, exist_ok=True)

    proposals = read_jsonl(state_dir / "proposals.jsonl")
    audit = read_jsonl(state_dir / "audit.jsonl")
    verify(audit)
    decisions = {e["proposal_id"]: e for e in audit}
    for p in proposals:
        p["status"] = status_of(p, decisions, now)
        if p["id"] in decisions:
            p["decision"] = {k: decisions[p["id"]][k] for k in ("decision", "reason", "by", "at", "seq")}

    reps = {r["rep_id"]: r for r in rows(con, "select rep_id, name, territory_id, selling_hours_per_week from stg_crm_reps")}
    for p in proposals:
        p["rep_name"] = reps.get(p.get("rep_id") or "", {}).get("name")

    opportunities = rows(con, """
        select o.opp_key, o.kind, o.ocid, o.company_number, a.name as company_name, o.in_crm, o.title, o.buyer_name,
               o.itl1, regexp_extract(o.location_postcode, '^([A-Z]+)', 1) as postcode_area, o.best_product_line,
               o.value_gbp, o.value_status, o.is_framework, o.value_check, o.p_win, o.relevance, o.score,
               o.market_potential_gbp, o.match_confidence, o.notice_url, o.tender_deadline,
               coalesce(q.contacts, 0) as crm_contacts,
               m.rank as must_win_rank
        from fct_opportunity_scores o
        left join dim_accounts a using (company_number)
        left join (select company_number, sum(contacts) as contacts from mart_crm_quality
                   where company_number is not null group by 1) q using (company_number)
        left join mart_must_win m using (opp_key)
        order by o.score desc, o.opp_key
    """)

    territories = rows(con, """
        select t.territory_id, t.itl1, t.rep_count, t.market_potential_gbp, t.opportunities,
               r.proposed_reps, t.market_potential_gbp / t.rep_count as per_rep_now,
               t.market_potential_gbp / r.proposed_reps as per_rep_proposed
        from mart_territory_potential t join decide_territory_rebalance r using (territory_id)
        order by t.territory_id
    """)
    areas = rows(con, "select postcode_area, territory_id from stg_crm_territory_areas order by 1")
    rebalance = {r["metric"]: {"before": r["before"], "after": r["after"]} for r in rows(con, "select * from decide_rebalance_summary")}

    rep_lists = rows(con, """
        select rep_id, priority, must_win, why, opp_key, action
        from mart_rep_priorities order by rep_id, priority
    """)

    health = rows(con, """
        select buyer_name, notices, awarded, share_with_value, share_located, share_suppliers_with_id,
               median_publication_lag_days, tenders_overdue_award, data_health_score
        from mart_buyer_data_health where notices >= 3 order by data_health_score, notices desc, buyer_name
    """)
    winners = rows(con, """
        select company_number, name, postcode, itl1, awards, awarded_value_gbp, in_crm
        from dim_accounts where awards > 0 order by awarded_value_gbp desc nulls last, company_number
    """)

    match_eval = rows(con, """select count(*) as suppliers, sum((band = 'auto' and predicted = coh_number)::int) as auto_correct,
                                     sum((band = 'auto')::int) as auto_links from stg_match_eval""")[0]
    coverage = rows(con, "select count(*) as winners, sum(in_crm::int) as in_crm from dim_accounts where awards > 0")[0]
    crm_settings = db.parent / "crm" / "settings.json"
    if crm_settings.exists():
        # the frozen CRM only knows winners up to this date, so later winners always show as missing
        coverage["crm_as_of"] = json.loads(crm_settings.read_text()).get("as_of")
    impact = rows(con, "select * from decide_impact")
    totals = rows(con, """select count(*) as opportunities, sum(market_potential_gbp) as market_potential_gbp, sum(score) as score
                          from fct_opportunity_scores""")[0]
    must_win = rows(con, "select count(*) as n, sum(score) as score from mart_must_win")[0]
    projects = rows(con, "select count(*) as n from int_projects where duplicate_of is null")[0]

    counts = {s: sum(1 for p in proposals if p["status"] == s) for s in ("pending", "approved", "rejected", "expired")}
    summary = {
        "generated_at": now.isoformat(timespec="seconds"),
        "window": manifest["window"],
        "synthetic_note": SYNTHETIC_NOTE,
        "sources": status,
        "projects": projects["n"],
        "opportunities": totals["opportunities"],
        "market_potential_gbp": totals["market_potential_gbp"],
        "must_win": {"count": must_win["n"], "score_share": must_win["score"] / totals["score"]},
        "coverage": coverage,
        "match_eval": match_eval,
        "rebalance": rebalance,
        "impact": impact,
        "proposals": counts,
        "audit_entries": len(audit),
        "regions": ITL1,
    }

    files = {
        "summary.json": summary,
        "opportunities.json": opportunities,
        "territories.json": {"territories": territories, "areas": areas, "area_names": area_names(con, companies)},
        "reps.json": {"reps": list(reps.values()), "items": rep_lists},
        "proposals.json": sorted(proposals, key=lambda p: (p["status"] != "pending", -(p["evidence"]["score"] or 0))),
        "audit.json": audit,
        "health.json": health,
        "winners.json": winners,
    }
    for name, payload in files.items():
        (out / name).write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
    return summary
