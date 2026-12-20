import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path

from atlas.ingest.ocds import FetchResult, fetch, write_manifest


def main(argv=None):
    p = argparse.ArgumentParser(description="Fetch construction notices from Find a Tender and Contracts Finder")
    p.add_argument("--start", required=True, help="YYYY-MM-DD")
    p.add_argument("--end", required=True, help="YYYY-MM-DD (exclusive)")
    p.add_argument("--out", default="data/raw/notices")
    p.add_argument("--sources", default="fts,cf")
    p.add_argument("--all-categories", action="store_true")
    args = p.parse_args(argv)

    start, end = datetime.fromisoformat(args.start), datetime.fromisoformat(args.end)
    out = Path(args.out)
    results = []
    for source in args.sources.split(","):
        day = start
        chunk = timedelta(days=7)
        while day < end:
            stop = min(day + chunk, end)
            r = fetch(source, day, stop, out / f"{source}-{day:%Y%m%d}.jsonl.gz",
                      construction_only=not args.all_categories)
            print(f"{source} {day:%Y-%m-%d}..{stop:%Y-%m-%d}: {r.pages} pages, {r.releases} releases, kept {r.kept}, "
                  f"{r.splits} re-asked windows")
            results.append(r)
            day = stop
    manifest = out / "manifest.json"
    sources = args.sources.split(",")
    if manifest.exists():
        # refetching one source keeps the other source's record if the window is the same
        old = json.loads(manifest.read_text())
        if old.get("window") == [start.isoformat(), end.isoformat()]:
            kept = [FetchResult(**r) for r in old["sources"] if r["source"] not in sources]
            results = kept + results
    write_manifest(manifest, results, start, end)


if __name__ == "__main__":
    main()
