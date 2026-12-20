import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from atlas.agent import rules
from atlas.agent.audit import AuditError, decide, read_jsonl, verify
from atlas.agent.run import fetch_sources, prune
from atlas.agent.state import AgentState
from atlas.ingest.ocds import SourceError

NOW = datetime(2026, 12, 3, 6, 17, tzinfo=timezone.utc)  # a Thursday


def cand(**kw):
    base = dict(kind="award", ocid="o1", company_number="00000001", company_name="ACME LTD", in_crm=True,
                title="Roof works", buyer_name="Northshire Council", itl1="TLE", product_line="roofing_cladding",
                value_gbp=500_000, value_status="reported", market_potential_gbp=200_000, p_win=0.2, relevance=0.9,
                score=36_000, match_confidence=1.0, notice_url="https://example.invalid/n", tender_deadline=None,
                rep_id="R0001", territory_id="TLE-01", past_winners=[])
    return rules.Candidate(**(base | kw))


def test_award_to_known_account_becomes_contact_proposal():
    p = rules.propose(cand(), new_account_threshold=1e9)
    assert p["rule"] == "contact_winner" and "ACME LTD" in p["text"] and p["flags"] == []


def test_award_to_unknown_company_only_proposed_when_score_is_high():
    assert rules.propose(cand(in_crm=False, score=10), new_account_threshold=100) is None
    assert rules.propose(cand(in_crm=False, score=500), new_account_threshold=100)["rule"] == "create_account"


def test_tender_brief_names_past_winners_and_needs_value_and_fit():
    p = rules.propose(cand(kind="tender", company_number=None, company_name=None, tender_deadline="2027-01-15 12:00:00",
                           past_winners=["A LTD", "B LTD"]), 1e9)
    assert p["rule"] == "brief_tender" and "closes 15 Jan 2027" in p["text"] and "A LTD, B LTD" in p["text"]
    assert rules.propose(cand(kind="tender", value_gbp=10_000), 1e9) is None
    assert rules.propose(cand(kind="tender", relevance=0.4), 1e9) is None


def test_weak_match_and_estimated_value_are_flagged():
    p = rules.propose(cand(match_confidence=0.82, value_status="estimated", is_framework=True), 1e9)
    assert p["flags"] == ["verify match first", "value estimated", "framework value"]


def test_select_caps_per_rep_and_skips_existing():
    cs = [cand(ocid=f"o{i}", score=1000 - i) for i in range(8)]
    existing = {rules.proposal_id("contact_winner", "o0", "00000001")}
    out, counts = rules.select(cs, existing, 1e9, NOW)
    assert len(out) == rules.MAX_PER_REP_PER_DAY
    assert counts == {"considered": 8, "no_rule": 0, "already_proposed": 1, "capped": 2, "proposed": 5}
    assert out[0]["ocid"] == "o1"
    assert out[0]["expires_at"] == (NOW + timedelta(days=14)).isoformat(timespec="seconds")


def test_status_expires_undecided_proposals():
    p = {"id": "x", "expires_at": (NOW - timedelta(seconds=1)).isoformat()}
    assert rules.status_of(p, {}, NOW) == "expired"
    assert rules.status_of(p, {"x": {"decision": "approve"}}, NOW) == "approved"
    assert rules.status_of(p, {"x": {"decision": "reject"}}, NOW) == "rejected"


def test_failed_source_is_marked_stale_and_keeps_its_high_water(tmp_path):
    state = AgentState()
    state.sources["fts"].high_water = "2026-12-02T06:17:00"

    def fetcher(source, start, end, out):
        if source == "fts":
            out.write_text("partial")
            raise SourceError("HTTP 503")
        out.write_text("ok")
        return SimpleNamespace(pages=2, kept=4)

    status = fetch_sources(state, tmp_path, NOW, fetcher)
    assert status["fts"]["stale"] and "503" in status["fts"]["note"]
    assert state.sources["fts"].high_water == "2026-12-02T06:17:00"
    assert not list(tmp_path.glob("fts-*"))
    assert not status["cf"]["stale"] and state.sources["cf"].high_water == "2026-12-03T06:17:00+00:00"


def test_empty_weekday_is_noted_but_not_stale(tmp_path):
    status = fetch_sources(AgentState(), tmp_path, NOW, lambda *a: SimpleNamespace(pages=1, kept=0))
    assert not status["cf"]["stale"] and "no construction notices" in status["cf"]["note"]


def test_prune_drops_files_outside_the_window(tmp_path):
    (tmp_path / "fts-202608010617.jsonl.gz").write_text("")
    (tmp_path / "fts-202612010617.jsonl.gz").write_text("")
    prune(tmp_path, NOW)
    assert [f.name for f in tmp_path.iterdir()] == ["fts-202612010617.jsonl.gz"]


@pytest.fixture
def state_dir(tmp_path):
    props = [{"id": "p1", "text": "a"}, {"id": "p2", "text": "b"}]
    (tmp_path / "proposals.jsonl").write_text("\n".join(json.dumps(p) for p in props) + "\n")
    return tmp_path


def test_decisions_chain_and_detect_tampering(state_dir):
    decide(state_dir, "p1", "approve", "", "jay")
    decide(state_dir, "p2", "reject", "Already a customer through a merchant", "jay")
    entries = read_jsonl(state_dir / "audit.jsonl")
    verify(entries)
    assert [e["seq"] for e in entries] == [1, 2] and entries[1]["prev_hash"] == entries[0]["hash"]
    entries[0]["decision"] = "reject"
    with pytest.raises(AuditError, match="changed"):
        verify(entries)
    with pytest.raises(AuditError, match="link"):
        verify(entries[1:])


def test_decision_rules(state_dir):
    with pytest.raises(AuditError, match="reason"):
        decide(state_dir, "p1", "reject", "  ", "jay")
    with pytest.raises(AuditError, match="no proposal"):
        decide(state_dir, "zzz", "approve", "", "jay")
    decide(state_dir, "p1", "approve", "", "jay")
    with pytest.raises(AuditError, match="already"):
        decide(state_dir, "p1", "approve", "", "jay")


def test_names_and_titles_are_tidied_for_proposal_text():
    c = cand(kind="tender", title="Windows Programme \n", buyer_name=" Broadacres  HA", relevance=0.9, value_gbp=5e6,
             tender_deadline="2027-01-05")
    assert rules.propose(c, new_account_threshold=1e9)["text"].startswith("Brief: Broadacres HA is tendering Windows Programme, closes 5 Jan 2027.")


def test_state_from_an_older_fetcher_refetches_the_window(tmp_path):
    from atlas.agent.state import AgentState
    p = tmp_path / "state.json"
    p.write_text(json.dumps({"sources": {"cf": {"high_water": "2026-12-19T06:17:00+00:00"}}, "last_run": None,
                             "last_success": None}))
    s = AgentState.load(p)
    assert s.sources["cf"].high_water is None
    s.sources["cf"].high_water = "2026-12-20T06:17:00+00:00"
    s.save(p)
    assert AgentState.load(p).sources["cf"].high_water == "2026-12-20T06:17:00+00:00"
