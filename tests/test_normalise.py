import pytest

from atlas.matching.normalise import block_token, normalise_name


@pytest.mark.parametrize("raw, expected", [
    ("MORGAN SINDALL CONSTRUCTION & INFRASTRUCTURE LTD", "morgan sindall construction and infrastructure"),
    ("Morgan Sindall Construction and Infrastructure Limited", "morgan sindall construction and infrastructure"),
    ("J C Watson Mechanical Limited", "jc watson mechanical"),
    ("Smith Bros T/A Smith Builders", "smith brothers"),
    ("Café Construction (UK) Ltd.", "cafe construction"),
    ("  ", None),
    (None, None),
])
def test_normalise_name(raw, expected):
    assert normalise_name(raw) == expected


def test_block_token_skips_generic_words():
    assert block_token("construction services hartley") == "hartley"
    assert block_token("building") == "building"
    assert block_token(None) is None
