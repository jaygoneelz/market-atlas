import pytest

from atlas.ingest.companies_house import latest_snapshot_name, normalise_company_number


@pytest.mark.parametrize("raw, expected", [("1234567", "01234567"), ("01234567", "01234567"), ("NI059358", "NI059358"),
                                           ("SC 12345", "SC012345"), ("3320855", "03320855")])
def test_normalise_company_number(raw, expected):
    assert normalise_company_number(raw) == expected


def test_latest_snapshot_name_picks_newest():
    html = '<a href="BasicCompanyDataAsOneFile-2026-11-30.zip"></a><a href="BasicCompanyDataAsOneFile-2026-12-19.zip">'
    assert latest_snapshot_name(html) == "BasicCompanyDataAsOneFile-2026-12-19.zip"
