"""Daily agent: fetch new notices, keep the last good data if a source fails, rebuild the model, propose actions."""
import argparse
import gzip
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

from atlas.agent import rules
from atlas.agent.audit import read_jsonl
from atlas.agent.export import build as export
from atlas.agent.state import AgentState, now_iso
from atlas.ingest.ocds import SourceError, fetch

ROOT = Path(__file__).resolve().parents[2]
WINDOW_DAYS = 90
FIRST_RUN_LOOKBACK_DAYS = 7


def fetch_sources(state: AgentState, raw: Path, now: datetime, fetcher=fetch) -> dict:
    status = {}
    for source, s in state.sources.items():
        start = datetime.fromisoformat(s.high_water) - timedelta(days=1) if s.high_water else now - timedelta(days=WINDOW_DAYS)
        start = start.replace(tzinfo=None)
        end = now.replace(tzinfo=None)
        out = raw / f"{source}-{now:%Y%m%d%H%M}.jsonl.gz"
        try:
            result = fetcher(source, start, end, out)
            if result.pages == 0:
                raise SourceError("no pages returned")
            s.high_water, s.last_ok, s.last_error, s.stale, s.last_count = now.isoformat(timespec="seconds"), now_iso(), None, False, result.kept
            if result.kept == 0 and now.weekday() < 5:
                s.last_error = "no construction notices published since the last run"
        except (SourceError, OSError, ValueError) as e:
            out.unlink(missing_ok=True)
            s.stale, s.last_error = True, str(e)[:300]
        status[source] = {"last_ok": s.last_ok, "stale": s.stale, "note": s.last_error, "new_notices": 0 if s.stale else s.last_count}
    return status


def prune(raw: Path, now: datetime) -> None:
    cutoff = (now - timedelta(days=WINDOW_DAYS + 10)).strftime("%Y%m%d")
    for f in raw.glob("*.jsonl.gz"):
        stamp = f.name.split("-")[-1][:8]
        if stamp.isdigit() and stamp < cutoff:
            f.unlink()


def write_manifest(raw: Path, now: datetime) -> dict:
    manifest = {"fetched_at": now_iso(), "window": [(now - timedelta(days=WINDOW_DAYS)).isoformat(timespec="seconds"),
                                                     now.isoformat(timespec="seconds")], "sources": []}
    (raw / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def rebuild(raw: Path, work: Path, companies: Path, crm: Path) -> None:
    raw, work, companies, crm = (x.resolve() for x in (raw, work, companies, crm))
    env = os.environ | {"NOTICES": str(raw / "*.jsonl.gz"), "COMPANIES": str(companies), "WORK": str(work),
                        "REPORT": str(work / "data-quality.md"), "DECISION_PACK": str(work / "decision-pack.md"),
                        "FROZEN_CRM": str(crm)}
    subprocess.run([str(ROOT / "scripts" / "pipeline.sh")], check=True, env=env)


def candidates(db: Path, since: datetime) -> tuple[list[rules.Candidate], float]:
    con = duckdb.connect(str(db), read_only=True)
    threshold = con.execute(f"""select quantile_cont(score, {rules.NEW_ACCOUNT_SCORE_QUANTILE})
                                from fct_opportunity_scores where kind = 'award'""").fetchone()[0] or 0
    rows = con.execute("""
        with home as (
            select opp_key, first(territory_id order by share desc, territory_id) as territory_id from mart_opportunity_territory group by 1
        ),
        lead as (select territory_id, min(rep_id) as rep_id from stg_crm_reps group by 1),
        past as (
            select buyer_name_norm, list(distinct supplier_name order by supplier_name) as winners
            from fct_awards where band = 'auto' and not placeholder_supplier group by 1
        )
        select o.kind, o.ocid, o.company_number, a.name, o.in_crm, o.title, o.buyer_name, o.itl1, o.best_product_line,
               o.value_gbp, o.value_status, o.market_potential_gbp, o.p_win, o.relevance, o.score, o.match_confidence,
               o.notice_url, cast(o.tender_deadline as varchar), coalesce(o.owner_rep_id, l.rep_id), h.territory_id,
               coalesce(pw.winners, []), o.is_framework, o.value_check
        from fct_opportunity_scores o
        join int_projects p using (ocid)
        left join dim_accounts a using (company_number)
        left join home h using (opp_key)
        left join lead l using (territory_id)
        left join past pw on pw.buyer_name_norm = p.buyer_name_norm
        where p.last_updated >= ?
    """, [since.replace(tzinfo=None)]).fetchall()
    return [rules.Candidate(*r) for r in rows], threshold


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Run the market-scanning agent once")
    p.add_argument("--state", default="data/agent")
    p.add_argument("--companies", default="data/full/companies.parquet")
    p.add_argument("--crm", default="data/crm")
    p.add_argument("--out", default="app/public/data")
    p.add_argument("--offline", help="skip fetching and use these notices instead (e.g. data/sample/notices)")
    p.add_argument("--now", help="pretend the run happens at this UTC time (testing and offline demos)")
    args = p.parse_args(argv)

    now = datetime.fromisoformat(args.now).replace(tzinfo=timezone.utc) if args.now else datetime.now(timezone.utc)
    state_dir = Path(args.state)
    raw, work = state_dir / "raw", state_dir / "work"
    raw.mkdir(parents=True, exist_ok=True)
    state = AgentState.load(state_dir / "state.json")
    state.last_run = now.isoformat(timespec="seconds")

    if args.offline:
        for f in Path(args.offline).glob("*.jsonl.gz"):
            (raw / f.name).write_bytes(f.read_bytes())
        status = {s: {"last_ok": None, "stale": False, "note": f"offline run from {args.offline}", "new_notices": 0}
                  for s in state.sources}
    else:
        status = fetch_sources(state, raw, now)
        prune(raw, now)
    manifest = write_manifest(raw, now)
    state.save(state_dir / "state.json")

    if not any(raw.glob("*.jsonl.gz")):
        print("no notices at all, last good or new; nothing to build", file=sys.stderr)
        return 1

    rebuild(raw, work, Path(args.companies), Path(args.crm))

    since = (datetime.fromisoformat(state.last_success) - timedelta(days=1) if state.last_success
             else now - timedelta(days=FIRST_RUN_LOOKBACK_DAYS))
    found, threshold = candidates(work / "atlas.duckdb", since)
    existing = read_jsonl(state_dir / "proposals.jsonl")
    new, counts = rules.select(found, {e["id"] for e in existing}, threshold, now)
    with (state_dir / "proposals.jsonl").open("a") as fh:
        for prop in new:
            fh.write(json.dumps(prop, ensure_ascii=False) + "\n")

    all_failed = all(s["stale"] for s in status.values())
    if not all_failed:
        state.last_success = now.isoformat(timespec="seconds")
    state.save(state_dir / "state.json")
    run_log = {"at": now.isoformat(timespec="seconds"), "sources": status, "counts": counts}
    with (state_dir / "runs.jsonl").open("a") as fh:
        fh.write(json.dumps(run_log) + "\n")
    export(work / "atlas.duckdb", state_dir, Path(args.companies), manifest, status | {"counts": counts}, Path(args.out), now)
    print(json.dumps(run_log))
    if all_failed:
        print("every source failed; published the last good data and marked it stale", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
