import pytest

from atlas.decide.rebalance import Territory, allocate, bounds, spread, weighted_gini


def ts():
    return [Territory("A", 10, 1000.0), Territory("B", 10, 100.0), Territory("C", 4, 900.0), Territory("D", 6, 10.0)]


def test_headcount_is_unchanged():
    assert sum(allocate(ts()).values()) == 30


def test_every_territory_stays_within_its_bounds():
    out = allocate(ts())
    for t in ts():
        lo, hi = bounds(t)
        assert lo <= out[t.territory_id] <= hi


def test_reps_move_towards_potential_and_spread_narrows():
    before = {t.territory_id: t.reps for t in ts()}
    out = allocate(ts())
    assert out["C"] > before["C"] and out["D"] < before["D"]
    assert spread(ts(), out)["max_min_ratio"] < spread(ts(), before)["max_min_ratio"]


def test_minimum_of_two_reps_even_with_no_potential():
    out = allocate([Territory("A", 3, 0.0), Territory("B", 3, 500.0)])
    assert out["A"] >= 2


def test_impossible_bounds_raise():
    with pytest.raises(ValueError):
        allocate([Territory("A", 1, 10.0), Territory("B", 1, 10.0)])


def test_weighted_gini():
    assert weighted_gini([5, 5, 5], [1, 2, 3]) == pytest.approx(0.0)
    assert weighted_gini([0, 0, 0, 10], [1, 1, 1, 1]) == pytest.approx(0.75)
