import pytest
from pyspark.sql import Row

from atlas.spark.clean_notices import build_award_suppliers, build_projects, read_releases
from atlas.spark.resolve import prepare_companies, prepare_left, resolve

pytestmark = pytest.mark.spark


@pytest.fixture(scope="module")
def releases(spark, notices_dir):
    return read_releases(spark, str(notices_dir / "*.jsonl.gz")).cache()


def test_projects_roll_up_releases_to_latest_stage(releases):
    rows = {r.ocid: r for r in build_projects(releases).collect()}
    p = rows["ocds-x-001"]
    assert p.stage == "award"
    assert p.regime == "procurement_act_2023"
    assert p.cpv_codes == ["45261000"]
    assert p.tender_value_gbp == 250000
    assert p.awarded_value_gbp == 240000
    assert p.delivery_itl1 == ["TLE"]
    assert p.buyer_postcode == "LS1 1UR"


def test_notice_links_point_at_human_readable_pages(releases):
    rows = {r.ocid: r for r in build_projects(releases).collect()}
    assert rows["ocds-x-001"].notice_url == "https://www.find-tender.service.gov.uk/procurement/ocds-x-001"
    assert rows["ocds-y-002"].notice_url == "https://www.contractsfinder.service.gov.uk/Notice/f5edbd65-8f78-4571-b03c-9394bbd2be0b"


def test_duplicate_releases_from_overlapping_windows_are_dropped(releases):
    assert releases.count() == 3
    p = {r.ocid: r for r in build_projects(releases).collect()}["ocds-x-001"]
    assert p.release_count == 2
    assert build_award_suppliers(releases).filter("ocid = 'ocds-x-001'").count() == 2


def test_contracts_finder_project_gets_region_from_name(releases):
    p = {r.ocid: r for r in build_projects(releases).collect()}["ocds-y-002"]
    assert p.source == "cf" and p.cpv_main == "45233222" and p.delivery_itl1 == ["TLG"]


def test_award_suppliers_carry_ids_and_postcodes_but_no_contact_details(releases):
    df = build_award_suppliers(releases)
    assert not any(c for c in df.columns if "email" in c or "contact" in c or "telephone" in c)
    rows = {r.supplier_name: r for r in df.collect()}
    assert rows["Acme Roofing Ltd"].coh_number_raw == "1234567"
    assert rows["Acme Roofing Ltd"].supplier_postcode == "LS2 7AA"
    assert rows["Smith & Sons Surfacing"].supplier_postcode == "B70 0TX"
    assert rows["Smith & Sons Surfacing"].award_value == 78500


def test_resolve_bands(spark):
    companies = spark.createDataFrame([
        Row(company_number="00000001", name="HARTLEY ROOFING LIMITED", postcode="LS2 7AA", status="Active"),
        Row(company_number="00000002", name="NORTHGATE PLUMBING LTD", postcode="M1 1AE", status="Active"),
        Row(company_number="00000003", name="TWIN BUILDERS LIMITED", postcode="B1 1AA", status="Active"),
        Row(company_number="00000004", name="TWIN BUILDERS LTD", postcode="B1 1AA", status="Active"),
    ])
    left = spark.createDataFrame([
        Row(id="a", name="Hartley Roofing Ltd", postcode="LS2 7AA"),
        Row(id="b", name="Hartly Roofing", postcode=None),
        Row(id="c", name="Completely Different Co", postcode="EX1 1AA"),
        Row(id="d", name="Twin Builders", postcode="B1 1AA"),
    ])
    out = {r.l_id: r for r in resolve(prepare_left(left, "id", "name", "postcode"), prepare_companies(companies)).collect()}
    assert (out["a"].band, out["a"].company_number) == ("auto", "00000001")
    assert out["b"].band == "review" and out["b"].company_number == "00000001"
    assert out["c"].band == "no_match" and out["c"].company_number is None
    assert out["d"].band == "review" and out["d"].ambiguous
