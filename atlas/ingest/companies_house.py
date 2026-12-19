import argparse
import csv
import io
import re
import urllib.request
import zipfile
from pathlib import Path

import duckdb

INDEX_URL = "https://download.companieshouse.gov.uk/en_output.html"
BASE_URL = "https://download.companieshouse.gov.uk/"

# Construction (SIC 41-43) plus architecture and engineering (711xx), which wins a lot of works contracts
ACCOUNT_SIC_PREFIXES = ("41", "42", "43", "711")

COLUMNS = {
    "CompanyName": "name",
    "CompanyNumber": "company_number",
    "RegAddress.AddressLine1": "address_line1",
    "RegAddress.PostTown": "post_town",
    "RegAddress.PostCode": "postcode",
    "CompanyStatus": "status",
    "IncorporationDate": "incorporated",
    "SICCode.SicText_1": "sic_1",
    "SICCode.SicText_2": "sic_2",
    "SICCode.SicText_3": "sic_3",
    "SICCode.SicText_4": "sic_4",
}


def latest_snapshot_name(html: str | None = None) -> str:
    if html is None:
        with urllib.request.urlopen(INDEX_URL, timeout=60) as resp:
            html = resp.read().decode("utf-8", "replace")
    names = sorted(set(re.findall(r"BasicCompanyDataAsOneFile-\d{4}-\d{2}-\d{2}\.zip", html)))
    if not names:
        raise RuntimeError("no snapshot link found on the Companies House download page")
    return names[-1]


def download(dest_dir: Path) -> Path:
    name = latest_snapshot_name()
    dest = dest_dir / name
    if not dest.exists():
        dest_dir.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".part")
        urllib.request.urlretrieve(BASE_URL + name, tmp)
        tmp.rename(dest)
    return dest


def coh_numbers_in_notices(paths) -> set[str]:
    import gzip, json
    found = set()
    for path in paths:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                for party in json.loads(line).get("parties") or []:
                    for ident in [party.get("identifier") or {}] + (party.get("additionalIdentifiers") or []):
                        if ident.get("scheme") == "GB-COH" and ident.get("id"):
                            found.add(normalise_company_number(str(ident["id"])))
    return found


def normalise_company_number(raw: str) -> str:
    n = re.sub(r"[^0-9A-Za-z]", "", raw).upper()
    return n.zfill(8) if n.isdigit() else (n[:2] + n[2:].zfill(6) if len(n) < 8 else n)


def extract(zip_path: Path, out_parquet: Path, extra_numbers: set[str] = frozenset(), work_dir: Path = Path("data/work")) -> int:
    work_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        member = zf.namelist()[0]
        csv_path = Path(zf.extract(member, work_dir))
    out_parquet.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("create table extra (company_number varchar)")
    if extra_numbers:
        con.executemany("insert into extra values (?)", [(n,) for n in extra_numbers])
    cols = ", ".join(f'trim("{old}") as {new}' for old, new in COLUMNS.items())
    sic_prefix = " or ".join(f"sic_{i} like '{p}%'" for i in range(1, 5) for p in ACCOUNT_SIC_PREFIXES)
    con.execute(f"""
        create table companies as
        with raw as (select {cols} from read_csv('{csv_path}', header=true, all_varchar=true, quote='"', null_padding=true)),
        coded as (select * replace ({', '.join(f"split_part(sic_{i}, ' - ', 1) as sic_{i}" for i in range(1, 5))}) from raw)
        select * from coded
        where ({sic_prefix}) or company_number in (select company_number from extra)
    """)
    con.execute(f"copy (select {', '.join(COLUMNS.values())} from companies) to '{out_parquet}' (format parquet, compression zstd)")
    n = con.execute("select count(*) from companies").fetchone()[0]
    csv_path.unlink()
    return n


def main(argv=None):
    p = argparse.ArgumentParser(description="Download and extract construction companies from Companies House")
    p.add_argument("--raw-dir", default="data/raw/companies_house")
    p.add_argument("--zip", help="use an already downloaded snapshot")
    p.add_argument("--out", default="data/full/companies.parquet")
    p.add_argument("--notices", default="data/raw/notices", help="also keep companies named by id in these notices")
    args = p.parse_args(argv)
    zip_path = Path(args.zip) if args.zip else download(Path(args.raw_dir))
    notices = sorted(Path(args.notices).glob("*.jsonl.gz")) if args.notices else []
    n = extract(zip_path, Path(args.out), coh_numbers_in_notices(notices))
    print(f"{zip_path.name}: kept {n} companies -> {args.out}")


if __name__ == "__main__":
    main()
