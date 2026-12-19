"""Build the small committed sample: three months of notices and a regional slice of the company register."""
import argparse
import shutil
from pathlib import Path

import duckdb

from atlas.ingest.companies_house import coh_numbers_in_notices

# Two or three postcode areas per region, so the sample keeps a national shape at a fraction of the size
SAMPLE_AREAS = ["NE", "SR", "L", "WA", "LS", "HU", "NG", "LE", "CV", "WV", "CB", "NR", "ME", "BN",
                "BS", "EX", "CF", "SA", "EH", "AB", "SE", "E"]


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--notices", default="data/raw/notices")
    p.add_argument("--companies", default="data/full/companies.parquet")
    p.add_argument("--out", default="data/sample")
    args = p.parse_args(argv)
    out = Path(args.out)
    (out / "notices").mkdir(parents=True, exist_ok=True)
    for f in Path(args.notices).glob("*"):
        shutil.copy(f, out / "notices" / f.name)
    ids = coh_numbers_in_notices(sorted(Path(args.notices).glob("*.jsonl.gz")))
    con = duckdb.connect()
    con.execute("create table ids (n varchar)")
    con.executemany("insert into ids values (?)", [(i,) for i in ids])
    areas = ", ".join(f"'{a}'" for a in SAMPLE_AREAS)
    con.execute(f"""
        copy (select * from '{args.companies}'
              where regexp_extract(postcode, '^([A-Z]+)', 1) in ({areas}) or company_number in (select n from ids))
        to '{out}/companies.parquet' (format parquet, compression zstd)
    """)
    n = con.execute(f"select count(*) from '{out}/companies.parquet'").fetchone()[0]
    print(f"sample: {n} companies, {len(list((out / 'notices').glob('*.jsonl.gz')))} notice files")


if __name__ == "__main__":
    main()
