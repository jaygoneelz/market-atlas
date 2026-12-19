import collections

import pytest

from atlas.synth.crm import Settings, generate, messy_name


def universe(n=4000):
    areas = [("LS", "TLE"), ("M", "TLD"), ("B", "TLG"), ("E", "TLI"), ("BS", "TLK")]
    out = []
    for i in range(n):
        area, region = areas[i % len(areas)]
        out.append({"company_number": f"{i:08d}", "name": f"COMPANY {i} BUILDERS LIMITED", "postcode": f"{area}{i % 9 + 1} 1AA",
                    "status": "Active", "sic_1": "41201", "itl1": region, "postcode_area": area, "award_winner": i % 10 == 0})
    return out


@pytest.fixture(scope="module")
def tables():
    return generate(universe(), Settings(reps=60, accounts=1500, opportunities=5000))


def test_generation_is_deterministic():
    s = Settings(reps=20, accounts=300, opportunities=500)
    a, b = generate(universe(1000), s), generate(universe(1000), s)
    assert a["crm_accounts"] == b["crm_accounts"] and a["opportunities"] == b["opportunities"]


def test_headcount_adds_up(tables):
    assert len(tables["reps"]) == 60
    assert sum(t["rep_count"] for t in tables["territories"]) == 60


def test_planted_mess_is_roughly_at_the_configured_rates(tables):
    acc = tables["crm_accounts"]
    missing_pc = sum(a["postcode"] is None for a in acc) / len(acc)
    assert 0.10 < missing_pc < 0.25
    truth = tables["_truth_accounts"]
    assert any(t["duplicate_of"] for t in truth)
    assert any(t["company_number"] is None for t in truth)
    stale_or_missing = sum(o["value_gbp"] is None for o in tables["opportunities"]) / len(tables["opportunities"])
    assert 0.04 < stale_or_missing < 0.12


def test_contacts_never_use_real_email_domains(tables):
    emails = [c["email"] for c in tables["contacts"] if c["email"]]
    assert emails and all(e.endswith("@example.invalid") for e in emails)


def test_every_opportunity_points_at_a_known_account_and_rep(tables):
    accounts = {a["crm_account_id"] for a in tables["crm_accounts"]}
    reps = {r["rep_id"] for r in tables["reps"]}
    assert all(o["crm_account_id"] in accounts and o["rep_id"] in reps for o in tables["opportunities"])


def test_messy_name_changes_spelling_but_keeps_it_recognisable():
    import random
    rng = random.Random(1)
    variants = collections.Counter(messy_name(rng, "HARTLEY CONSTRUCTION LIMITED") for _ in range(200))
    assert len(variants) > 5
    from rapidfuzz.fuzz import partial_ratio
    assert all(partial_ratio("hartley", v.lower()) >= 70 for v in variants)
