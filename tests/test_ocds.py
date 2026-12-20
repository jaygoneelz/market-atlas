import gzip
import io
import json
import urllib.error
from datetime import datetime

import pytest

from atlas.ingest import ocds


def rel(i, cpv="45000000"):
    return {"id": f"r{i}", "ocid": f"o{i}", "date": "2026-01-01", "tender": {"classification": {"id": cpv}}}


def test_fetch_follows_next_links_filters_and_dedupes(tmp_path):
    pages = {
        "p1": {"releases": [rel(1), rel(2, "72000000"), rel(3)], "links": {"next": "p2"}},
        "p2": {"releases": [rel(3), rel(4)], "links": {"next": "p3"}},
        "p3": {"releases": []},
    }
    calls = []

    def get(url):
        key = "p1" if url.startswith("http") else url
        calls.append(key)
        return pages[key]

    out = tmp_path / "x.jsonl.gz"
    r = ocds.fetch("fts", datetime(2026, 1, 1), datetime(2026, 1, 2), out, get=get, pause=0)
    ids = [json.loads(line)["id"] for line in gzip.open(out, "rt")]
    assert calls == ["p1", "p2", "p3"]
    assert ids == ["r1", "r3", "r4"]
    assert (r.releases, r.kept) == (5, 3)


def test_construction_filter_reads_item_level_codes():
    r = {"tender": {"items": [{"additionalClassifications": [{"id": "45261000"}]}]}}
    assert ocds.is_construction(r)
    assert not ocds.is_construction({"tender": {"items": [{"classification": {"id": "79000000"}}]}})


def _http_error(code, retry_after=None):
    headers = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError("u", code, "x", headers, io.BytesIO(b""))


def test_get_retries_429_using_retry_after(monkeypatch):
    attempts = iter([_http_error(429, "7"), io.BytesIO(b'{"ok": 1}')])
    waits = []

    def fake_urlopen(req, timeout):
        x = next(attempts)
        if isinstance(x, Exception):
            raise x
        return x

    monkeypatch.setattr(ocds.urllib.request, "urlopen", fake_urlopen)
    assert ocds._get("https://example.invalid/x", sleep=waits.append) == {"ok": 1}
    assert waits == [7.0]


def test_contracts_finder_403_waits_five_minutes_then_gives_up(monkeypatch):
    def fake_urlopen(req, timeout):
        raise _http_error(403)

    monkeypatch.setattr(ocds.urllib.request, "urlopen", fake_urlopen)
    waits = []
    with pytest.raises(ocds.SourceError):
        ocds._get("https://example.invalid/x", max_attempts=3, sleep=waits.append)
    assert waits == [300, 300]


def test_first_page_url_uses_each_sources_parameters():
    u = ocds.first_page_url("cf", datetime(2026, 9, 1), datetime(2026, 9, 8))
    assert "publishedFrom=2026-09-01T00%3A00%3A00" in u and "limit=100" in u
    assert "updatedFrom" in ocds.first_page_url("fts", datetime(2026, 9, 1), datetime(2026, 9, 8))


def test_cut_off_windows_are_split_until_nothing_is_lost(tmp_path):
    # a fake Contracts Finder: newest first, 100 per page, and no next link after 600 results
    from urllib.parse import parse_qs, urlparse
    from datetime import timedelta

    day = datetime(2026, 10, 1)
    notices = [{"id": f"n{i}", "ocid": f"o{i}", "date": (day + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "tender": {"classification": {"id": "45000000"}}} for i in range(1400)]

    def get(url):
        q = parse_qs(urlparse(url).query)
        a, b = (datetime.fromisoformat(q[k][0]) for k in ("publishedFrom", "publishedTo"))
        offset = int(q.get("offset", ["0"])[0])
        hits = sorted((n for n in notices if a <= datetime.fromisoformat(n["date"][:19]) < b),
                      key=lambda n: n["date"], reverse=True)[:600]
        page = hits[offset:offset + 100]
        more = offset + 100 < len(hits)
        return {"releases": page, "links": {"next": f"{url.split('&offset')[0]}&offset={offset + 100}"} if more else {}}

    out = tmp_path / "cf.jsonl.gz"
    r = ocds.fetch("cf", day, day + timedelta(days=1), out, get=get, pause=0)
    ids = {json.loads(line)["id"] for line in gzip.open(out, "rt")}
    assert ids == {n["id"] for n in notices}
    assert r.splits >= 1 and not r.errors
