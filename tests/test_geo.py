import pytest

from atlas.geo import normalise_postcode, postcode_in_text, region_code_to_itl1


@pytest.mark.parametrize("raw, expected", [("ls27aa", "LS2 7AA"), ("SW1A 1AA", "SW1A 1AA"), ("M1 1AE", "M1 1AE"),
                                           ("not a postcode", None), ("", None)])
def test_normalise_postcode(raw, expected):
    assert normalise_postcode(raw) == expected


def test_postcode_in_free_text_address():
    assert postcode_in_text("Golds Green House\r\nShaw Street\r\nWest Bromwich B70 0TX") == "B70 0TX"
    assert postcode_in_text("Weston Yard, Albury, Guildford, Surrey GU5 9AF") == "GU5 9AF"


@pytest.mark.parametrize("raw, expected", [("UKD34", "TLD"), ("UKI", "TLI"), ("TLM", "TLM"),
                                           ("East Midlands", "TLF"), ("UK", None), ("Any region", None)])
def test_region_code_to_itl1(raw, expected):
    assert region_code_to_itl1(raw) == expected
