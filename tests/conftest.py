import gzip
import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def release(ocid, rid, date, tag, **extra):
    r = {"ocid": ocid, "id": rid, "date": date, "tag": tag, "_source": extra.pop("_source", "fts"),
         "buyer": {"id": "B1", "name": "Northshire County Council"}}
    r.update(extra)
    return r


BUYER = {"id": "B1", "name": "Northshire County Council", "roles": ["buyer"],
         "identifier": {"scheme": "GB-PPON", "id": "PABC-1234-XYZW"},
         "address": {"postalCode": "LS1 1UR", "region": "UKE42"},
         "contactPoint": {"name": "Pat Example", "email": "pat@example.invalid", "telephone": "0000"}}


@pytest.fixture(scope="session")
def notices_dir(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("notices")
    tender = {"id": "T1", "title": "Roof replacement at Ashgrove School", "description": "Strip and re-roof.",
              "status": "active", "value": {"amount": 250000, "amountGross": 300000, "currency": "GBP"},
              "legalBasis": {"id": "2023/54"}, "tenderPeriod": {"endDate": "2026-10-01T12:00:00Z"},
              "items": [{"id": "1", "additionalClassifications": [{"scheme": "CPV", "id": "45261000"}],
                         "deliveryAddresses": [{"region": "UKE42"}]}]}
    rows = [
        release("ocds-x-001", "r1", "2026-09-02T09:00:00Z", ["tender"], parties=[BUYER], tender=tender),
        release("ocds-x-001", "r2", "2026-11-20T09:00:00Z", ["award", "contract"], tender=tender,
                parties=[BUYER,
                         {"id": "S1", "name": "Acme Roofing Ltd", "roles": ["supplier"],
                          "identifier": {"scheme": "GB-COH", "id": "1234567"},
                          "address": {"postalCode": "ls2 7aa", "region": "UKE42"}},
                         {"id": "S2", "name": "This contract was awarded to 3 suppliers", "roles": ["supplier"],
                          "identifier": {}, "address": {}}],
                awards=[{"id": "A1", "status": "active", "date": "2026-11-01T00:00:00Z",
                         "suppliers": [{"id": "S1", "name": "Acme Roofing Ltd"}, {"id": "S2", "name": "x"}]}],
                contracts=[{"id": "C1", "awardID": "A1", "dateSigned": "2026-11-02", "value": {"amount": 240000}}]),
        release("ocds-y-002", "f5edbd65-8f78-4571-b03c-9394bbd2be0b-917457", "2026-10-05T09:00:00Z", ["award"], _source="cf",
                tender={"id": "T2", "title": "Car park resurfacing", "status": "complete",
                        "classification": {"scheme": "CPV", "id": "45233222"},
                        "value": {"amount": 80000, "currency": "GBP"},
                        "items": [{"id": "1", "deliveryAddresses": [{"postalCode": "B3 1AQ"}, {"region": "West Midlands"}]}]},
                parties=[BUYER | {"address": {"postalCode": "B1 1BB"}},
                         {"id": "GB-COH-07654321", "name": "Smith & Sons Surfacing", "roles": ["supplier"],
                          "identifier": {"id": "07654321", "scheme": "GB-COH"},
                          "address": {"streetAddress": "Unit 4, Dock Road\r\nBirmingham B70 0TX"}}],
                awards=[{"id": "A9", "status": "active", "date": "2026-09-20T00:00:00Z", "value": {"amount": 78500},
                         "suppliers": [{"id": "GB-COH-07654321", "name": "Smith & Sons Surfacing"}]}]),
    ]
    with gzip.open(d / "fts-test.jsonl.gz", "wt") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    # overlapping fetch windows deliver the award release a second time
    with gzip.open(d / "fts-test-overlap.jsonl.gz", "wt") as fh:
        fh.write(json.dumps(rows[1]) + "\n")
    return d


@pytest.fixture(scope="session")
def spark():
    from atlas.spark.session import get_spark
    s = get_spark("tests")
    yield s
    s.stop()
