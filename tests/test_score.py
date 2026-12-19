from atlas.matching import score
from atlas.matching.normalise import normalise_name as n


def test_same_name_same_postcode_is_certain():
    assert score.confidence(n("Acme Roofing Ltd"), n("ACME ROOFING LIMITED"), "LS2 7AA", "LS2 7AA") == 1.0


def test_missing_postcode_caps_confidence_below_one():
    c = score.confidence(n("Acme Roofing Ltd"), n("ACME ROOFING LIMITED"), None, "LS2 7AA")
    assert c == score.NO_POSTCODE_FACTOR


def test_typo_with_same_district_lands_in_review_or_better():
    c = score.confidence(n("Acme Rofing Ltd"), n("ACME ROOFING LIMITED"), "LS2 8ZZ", "LS2 7AA")
    assert score.band(c) in ("auto", "review")


def test_different_company_elsewhere_is_no_match():
    c = score.confidence(n("Velta Construction"), n("Northgate Plumbing Ltd"), "CF37 5YR", "LS1 1AA")
    assert score.band(c) == "no_match"


def test_postcode_score_levels():
    assert score.postcode_score("CF37 5YR", "CF37 5YR") == 1.0
    assert score.postcode_score("CF37 5YR", "CF37 1AA") == 0.7
    assert score.postcode_score("CF37 5YR", "CF38 1AA") == 0.3
    assert score.postcode_score("M5 3YW", "ME5 1AA") == 0.0
    assert score.postcode_score(None, "ME5 1AA") is None


def test_ambiguous_top_match_is_never_auto():
    assert score.band(0.97, ambiguous=True) == "review"
