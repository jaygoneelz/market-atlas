from atlas.decide.simulate import ASSUMPTIONS, run

ITEMS = [
    {"market_potential_gbp": 1_000_000, "score": 150_000, "materials_share": 0.4, "newly_covered": True},
    {"market_potential_gbp": 500_000, "score": 100_000, "materials_share": 0.4, "newly_covered": False},
]


def test_cases_are_ordered():
    r = {c: run(ITEMS, stale_open_opps=100, selling_hours_per_week=30, case=c) for c in ("cautious", "central", "optimistic")}
    for metric in ("new_pipeline_gbp", "expected_revenue_gbp", "fte_freed_by_closing_stale"):
        assert r["cautious"][metric] < r["central"][metric] < r["optimistic"][metric]


def test_only_newly_covered_items_add_pipeline():
    r = run(ITEMS, 0, 30, "central")
    assert r["new_pipeline_gbp"] == 0.5 * 1_000_000


def test_central_case_leaves_materials_share_unchanged():
    assert ASSUMPTIONS["materials_share_shift"].central == 0
    assert run(ITEMS, 0, 30, "central")["expected_revenue_gbp"] == 0.5 * 250_000


def test_every_assumption_has_a_reason():
    assert all(a.reason and a.unit for a in ASSUMPTIONS.values())
