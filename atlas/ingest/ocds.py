import gzip
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER_AGENT = "market-atlas/0.1 (+https://github.com/jaygoneelz)"

SOURCES = {
    "fts": {
        "url": "https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages",
        "from_param": "updatedFrom",
        "to_param": "updatedTo",
        "date_format": "%Y-%m-%dT%H:%M:%S",
    },
    "cf": {
        "url": "https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search",
        "from_param": "publishedFrom",
        "to_param": "publishedTo",
        "date_format": "%Y-%m-%dT%H:%M:%S",
    },
}

CONSTRUCTION_PREFIXES = ("45",)


class SourceError(RuntimeError):
    pass


@dataclass
class FetchResult:
    source: str
    pages: int = 0
    releases: int = 0
    kept: int = 0
    cursor_end: str | None = None
    splits: int = 0
    errors: list[str] = field(default_factory=list)


def release_cpvs(release: dict) -> list[str]:
    tender = release.get("tender") or {}
    codes = []
    if tender.get("classification"):
        codes.append(tender["classification"].get("id"))
    for item in tender.get("items") or []:
        if item.get("classification"):
            codes.append(item["classification"].get("id"))
        for extra in item.get("additionalClassifications") or []:
            codes.append(extra.get("id"))
    return [str(c) for c in codes if c]


def is_construction(release: dict) -> bool:
    return any(c.startswith(CONSTRUCTION_PREFIXES) for c in release_cpvs(release))


def _get(url: str, max_attempts: int = 5, sleep=time.sleep) -> dict:
    delay = 5.0
    for attempt in range(1, max_attempts + 1):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 500, 502, 503, 504) and attempt < max_attempts:
                retry_after = e.headers.get("Retry-After") if e.headers else None
                # Contracts Finder signals rate limiting with 403 and asks for a 5 minute wait
                wait = float(retry_after) if retry_after and retry_after.isdigit() else (300 if e.code == 403 else delay)
                sleep(wait)
                delay *= 2
                continue
            raise SourceError(f"HTTP {e.code} for {url}") from e
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            if attempt < max_attempts:
                sleep(delay)
                delay *= 2
                continue
            raise SourceError(f"{type(e).__name__} for {url}: {e}") from e
    raise SourceError(f"gave up on {url}")


def first_page_url(source: str, start: datetime, end: datetime, limit: int = 100) -> str:
    cfg = SOURCES[source]
    params = {
        cfg["from_param"]: start.strftime(cfg["date_format"]),
        cfg["to_param"]: end.strftime(cfg["date_format"]),
        "limit": str(limit),
    }
    return f"{cfg['url']}?{urllib.parse.urlencode(params)}"


# Contracts Finder's search sometimes stops giving a next link part-way through (after 800 or 1,300 results on long
# windows, and after one page on 5 Oct 2026), silently losing the oldest notices. A query that ends on a full page with
# no next link may have been cut off, so it is asked again in two halves; a few complete windows get split needlessly.
CHUNK = {"fts": timedelta(days=7), "cf": timedelta(days=1)}
MIN_SPLIT = timedelta(hours=1)
PAGE_SIZE = 100


def _fetch_window(source, start, end, out, seen, result, construction_only, get, pause, max_pages):
    """One query. Returns True if it may have been cut off: it ended on a full page with no next link."""
    url = first_page_url(source, start, end, limit=PAGE_SIZE)
    ran_out, last_len = False, 0
    while url and result.pages < max_pages:
        page = get(url)
        result.pages += 1
        releases = page.get("releases") or []
        result.releases += len(releases)
        last_len = len(releases)
        for r in releases:
            key = r.get("id") or (r.get("ocid"), r.get("date"))
            if key in seen:
                continue
            seen.add(key)
            if construction_only and not is_construction(r):
                continue
            r["_source"] = source
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
            result.kept += 1
        next_url = (page.get("links") or {}).get("next")
        if not releases or next_url == url:
            break
        if not next_url:
            ran_out = True
            break
        url = next_url
        result.cursor_end = url
        if pause:
            time.sleep(pause)
    return ran_out and last_len >= PAGE_SIZE


def fetch(source: str, start: datetime, end: datetime, out_path: Path, construction_only: bool = True,
          get=_get, pause: float = 0.3, max_pages: int = 100_000) -> FetchResult:
    """Page through an OCDS endpoint in short windows and append matching releases to a gzipped JSONL file."""
    result = FetchResult(source=source)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    windows = []
    t = start
    while t < end:
        windows.append((t, min(t + CHUNK[source], end)))
        t = windows[-1][1]
    with gzip.open(out_path, "wt", encoding="utf-8") as out:
        while windows:
            a, b = windows.pop(0)
            if _fetch_window(source, a, b, out, seen, result, construction_only, get, pause, max_pages):
                if b - a > MIN_SPLIT:
                    mid = a + (b - a) / 2
                    windows[:0] = [(a, mid), (mid, b)]
                    result.splits += 1
                else:
                    result.errors.append(f"{a:%Y-%m-%d %H:%M}: still cut off at the smallest window")
    return result


def write_manifest(path: Path, results: list[FetchResult], start: datetime, end: datetime) -> None:
    manifest = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": [start.isoformat(), end.isoformat()],
        "sources": [r.__dict__ for r in results],
    }
    path.write_text(json.dumps(manifest, indent=2))
