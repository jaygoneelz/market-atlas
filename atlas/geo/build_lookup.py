import argparse
import zipfile
from pathlib import Path

import duckdb


def main(argv=None):
    p = argparse.ArgumentParser(description="Build postcode district -> ITL1 lookup from the ONS NSPL")
    p.add_argument("--zip", default="data/raw/nspl/nspl.zip")
    p.add_argument("--out", default="data/reference/postcode_district_itl1.csv")
    p.add_argument("--work", default="data/work/nspl")
    args = p.parse_args(argv)
    work = Path(args.work)
    with zipfile.ZipFile(args.zip) as zf:
        members = [m for m in zf.namelist() if "/multi_csv/" in m and m.endswith(".csv") and not m.endswith("_BT.csv")]
        zf.extractall(work, members)
    con = duckdb.connect()
    # Northern Ireland (BT) rows are excluded from the source because of their separate licence; they map to TLN by rule
    con.execute(f"""
        copy (
          with live as (
            select split_part(pcds, ' ', 1) as district,
                   case rgn26cd
                     when 'E12000001' then 'TLC' when 'E12000002' then 'TLD' when 'E12000003' then 'TLE'
                     when 'E12000004' then 'TLF' when 'E12000005' then 'TLG' when 'E12000006' then 'TLH'
                     when 'E12000007' then 'TLI' when 'E12000008' then 'TLJ' when 'E12000009' then 'TLK'
                     else case ctry26cd when 'W92000004' then 'TLL' when 'S92000003' then 'TLM' end
                   end as itl1
            from read_csv('{work}/**/*.csv', all_varchar=true, header=true)
            where doterm is null or doterm = ''
          ),
          counted as (select district, itl1, count(*) n from live where itl1 like 'TL_' group by 1, 2),
          ranked as (select *, row_number() over (partition by district order by n desc) rk,
                            sum(n) over (partition by district) total from counted)
          select district, itl1, round(n / total, 3)::double as share from ranked where rk = 1 order by district
        ) to '{args.out}' (header, delimiter ',')
    """)
    print(con.sql(f"select count(*) districts, avg(share) avg_share, min(share) min_share from read_csv('{args.out}')"))


if __name__ == "__main__":
    main()
