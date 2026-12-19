"""Synthetic CRM for a fictional building-products supplier.

Everything this module writes is invented. Accounts point at real Companies House records so that matching
can be tested against a known answer, but the relationships, contacts, reps, opportunities and outcomes are
generated. The messiness (typos, duplicates, gaps, stale stages) is deliberate and its rates are set below.
"""
import argparse
import json
import random
import string
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

import duckdb
from faker import Faker

SUPPLIER = "Fernbrook Building Products (fictional)"
PRODUCT_LINES = ["roofing_cladding", "drainage_groundworks", "insulation", "concrete_aggregates", "timber_joinery"]
STAGES_OPEN = ["lead", "qualified", "proposal", "negotiation"]


@dataclass
class Settings:
    seed: int = 20261219
    reps: int = 300
    accounts: int = 9000
    opportunities: int = 42000
    award_winner_share_in_crm: float = 0.45
    no_real_company_share: float = 0.04
    duplicate_share: float = 0.06
    missing_postcode_share: float = 0.15
    postcode_typo_share: float = 0.03
    name_noise_share: float = 0.55
    missing_value_share: float = 0.08
    stale_open_share: float = 0.25
    as_of: str = "2026-12-01"


def _typo(rng: random.Random, s: str) -> str:
    if len(s) < 4:
        return s
    i = rng.randrange(1, len(s) - 1)
    kind = rng.random()
    if kind < 0.35:
        return s[:i] + s[i + 1:]
    if kind < 0.7:
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    return s[:i] + rng.choice(string.ascii_lowercase) + s[i + 1:]


def messy_name(rng: random.Random, name: str) -> str:
    """How a rep might type a company name into a CRM."""
    s = name
    if rng.random() < 0.35:
        s = s.title()
    if rng.random() < 0.3:
        s = s.replace(" LIMITED", " Ltd").replace(" Limited", " Ltd")
    elif rng.random() < 0.15:
        s = s.replace(" LIMITED", "").replace(" Limited", "").replace(" LTD", "").replace(" Ltd", "")
    if rng.random() < 0.2:
        s = s.replace(" AND ", " & ").replace(" and ", " & ")
    if rng.random() < 0.12:
        s = s.replace(" CONSTRUCTION", " Constr").replace(" Construction", " Constr")
    if rng.random() < 0.25:
        s = _typo(rng, s)
    if rng.random() < 0.08:
        s = s + rng.choice([" (Leeds)", " - Head Office", " T/A " + s.split()[0].title() + " Builders", " ."])
    return s


def postcode_with_typo(rng: random.Random, pc: str) -> str:
    chars = list(pc)
    idx = [i for i, c in enumerate(chars) if c.isdigit()]
    if idx:
        i = rng.choice(idx)
        chars[i] = str((int(chars[i]) + rng.choice([1, 9])) % 10)
    return "".join(chars)


def load_universe(companies: Path, lookup: Path, award_numbers: set[str]) -> list[dict]:
    con = duckdb.connect()
    rows = con.execute(f"""
        select c.company_number, c.name, c.postcode, c.status, c.sic_1, l.itl1,
               regexp_extract(c.postcode, '^([A-Z]+)', 1) as postcode_area
        from '{companies}' c
        left join read_csv('{lookup}') l on l.district = split_part(c.postcode, ' ', 1)
        where c.status = 'Active' and l.itl1 is not null
        order by c.company_number
    """).fetchall()
    cols = ["company_number", "name", "postcode", "status", "sic_1", "itl1", "postcode_area"]
    out = [dict(zip(cols, r)) for r in rows]
    for r in out:
        r["award_winner"] = r["company_number"] in award_numbers
    return out


def build_territories(universe: list[dict]) -> dict[str, str]:
    """Split each region's postcode areas into territories of roughly equal company count (by count, not potential)."""
    by_region: dict[str, dict[str, int]] = {}
    for r in universe:
        by_region.setdefault(r["itl1"], {}).setdefault(r["postcode_area"], 0)
        by_region[r["itl1"]][r["postcode_area"]] += 1
    area_to_territory = {}
    for region, areas in sorted(by_region.items()):
        total = sum(areas.values())
        n_terr = max(1, round(total / 25000))
        target = total / n_terr
        k, acc = 1, 0
        for area, n in sorted(areas.items()):
            if acc >= target * k and k < n_terr:
                k += 1
            area_to_territory[area] = f"{region}-{k:02d}"
            acc += n
    return area_to_territory


def generate(universe: list[dict], settings: Settings) -> dict[str, list[dict]]:
    rng = random.Random(settings.seed)
    fake = Faker("en_GB")
    fake.seed_instance(settings.seed)
    as_of = date.fromisoformat(settings.as_of)

    area_to_territory = build_territories(universe)
    territories = sorted(set(area_to_territory.values()))

    # Headcount deliberately follows history, not market size: some territories get many more reps than they need
    weights = {t: rng.uniform(0.4, 2.2) for t in territories}
    total_w = sum(weights.values())
    reps = []
    alloc = {t: max(1, round(settings.reps * w / total_w)) for t, w in weights.items()}
    while sum(alloc.values()) > settings.reps:
        alloc[max(alloc, key=alloc.get)] -= 1
    while sum(alloc.values()) < settings.reps:
        alloc[min(alloc, key=alloc.get)] += 1
    for t in territories:
        for _ in range(alloc[t]):
            reps.append({
                "rep_id": f"R{len(reps) + 1:04d}", "name": fake.name(), "territory_id": t,
                "start_date": str(as_of - timedelta(days=rng.randint(90, 3650))),
                "selling_hours_per_week": rng.choice([24, 28, 30, 32]),
                "skill": round(rng.uniform(0.7, 1.3), 2),
            })
    reps_by_territory: dict[str, list[dict]] = {}
    for r in reps:
        reps_by_territory.setdefault(r["territory_id"], []).append(r)

    winners = [u for u in universe if u["award_winner"]]
    others = [u for u in universe if not u["award_winner"]]
    chosen_winners = [u for u in winners if rng.random() < settings.award_winner_share_in_crm]
    n_real = int(settings.accounts * (1 - settings.no_real_company_share))
    chosen = chosen_winners + rng.sample(others, max(0, min(len(others), n_real - len(chosen_winners))))

    accounts, truth = [], []

    def add_account(company: dict | None, duplicate_of: str | None = None):
        crm_id = f"ACC-{len(accounts) + 100001}"
        if company:
            name = messy_name(rng, company["name"]) if rng.random() < settings.name_noise_share else company["name"]
            pc = company["postcode"]
            if rng.random() < settings.missing_postcode_share:
                pc = None
            elif pc and rng.random() < settings.postcode_typo_share:
                pc = postcode_with_typo(rng, pc)
            territory = area_to_territory.get(company["postcode_area"])
        else:
            name = f"{fake.last_name()} {rng.choice(['Builders', 'Roofing', 'Groundworks', 'Construction', 'Joinery'])}"
            area = rng.choice(list(area_to_territory))
            pc, territory = None if rng.random() < 0.4 else f"{area}{rng.randint(1, 20)} {rng.randint(1, 9)}{rng.choice('ABDEFGHJLNPQRSTUWXYZ')}{rng.choice('ABDEFGHJLNPQRSTUWXYZ')}", area_to_territory[area]
        owner = rng.choice(reps_by_territory.get(territory) or reps)
        accounts.append({
            "crm_account_id": crm_id, "account_name": name, "postcode": pc,
            "sic_hint": (company or {}).get("sic_1") if rng.random() < 0.3 else None,
            "owner_rep_id": owner["rep_id"] if rng.random() > 0.05 else None,
            "created_date": str(as_of - timedelta(days=rng.randint(30, 3000))),
            "relationship": rng.choices(["none", "weak", "active", "strong"], [0.2, 0.35, 0.3, 0.15])[0],
        })
        truth.append({"crm_account_id": crm_id, "company_number": (company or {}).get("company_number"),
                      "duplicate_of": duplicate_of})
        return crm_id

    for company in chosen:
        first = add_account(company)
        if rng.random() < settings.duplicate_share:
            add_account(company, duplicate_of=first)
    for _ in range(round(settings.accounts * settings.no_real_company_share)):
        add_account(None)

    contacts = []
    titles = ["Buyer", "Procurement Manager", "Site Manager", "Contracts Manager", "Director", "Estimator", "Quantity Surveyor"]
    for a in accounts:
        for _ in range(rng.choices([0, 1, 2, 3, 4], [0.22, 0.33, 0.25, 0.13, 0.07])[0]):
            first, last = fake.first_name(), fake.last_name()
            contacts.append({
                "contact_id": f"C{len(contacts) + 1:06d}", "crm_account_id": a["crm_account_id"],
                "name": f"{first} {last}", "job_title": rng.choice(titles),
                "email": f"{first}.{last}@example.invalid".lower() if rng.random() > 0.2 else None,
                "last_touched": str(as_of - timedelta(days=int(rng.expovariate(1 / 200)))) if rng.random() > 0.15 else None,
            })

    rel_boost = {"none": 0.6, "weak": 0.85, "active": 1.15, "strong": 1.45}
    rep_by_id = {r["rep_id"]: r for r in reps}
    opportunities = []
    for i in range(settings.opportunities):
        a = rng.choice(accounts)
        rep = rep_by_id.get(a["owner_rep_id"]) or rng.choice(reps)
        created = as_of - timedelta(days=rng.randint(1, 1095))
        value = round(rng.lognormvariate(9.6, 1.1), -1)
        age = (as_of - created).days
        p_win = min(0.85, 0.22 * rel_boost[a["relationship"]] * rep["skill"] * (1.1 if value < 20000 else 0.85))
        if age > 120 and rng.random() < 0.85:
            stage = "won" if rng.random() < p_win else "lost"
            updated = created + timedelta(days=rng.randint(14, min(age, 240)))
        else:
            stage = rng.choice(STAGES_OPEN)
            stale = rng.random() < settings.stale_open_share
            updated = created + timedelta(days=rng.randint(0, 30)) if stale else as_of - timedelta(days=rng.randint(0, 45))
            if updated > as_of:
                updated = as_of
        opportunities.append({
            "opp_id": f"OPP-{i + 1:06d}", "crm_account_id": a["crm_account_id"], "rep_id": rep["rep_id"],
            "product_line": rng.choice(PRODUCT_LINES),
            "stage": stage,
            "value_gbp": None if rng.random() < settings.missing_value_share else value,
            "created_date": str(created), "last_updated": str(max(updated, created)),
            "close_date": str(updated) if stage in ("won", "lost") else None,
        })

    territory_rows = [{"territory_id": t, "itl1": t.split("-")[0], "rep_count": alloc[t]} for t in territories]
    area_rows = [{"postcode_area": a, "territory_id": t} for a, t in sorted(area_to_territory.items())]
    return {"reps": reps, "territories": territory_rows, "territory_areas": area_rows, "crm_accounts": accounts,
            "contacts": contacts, "opportunities": opportunities, "_truth_accounts": truth}


def write(tables: dict[str, list[dict]], out_dir: Path, settings: Settings) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    for name, rows in tables.items():
        tmp = out_dir / f"{name}.json"
        tmp.write_text(json.dumps(rows))
        con.execute(f"copy (select * from read_json_auto('{tmp}')) to '{out_dir / name}.parquet' (format parquet)")
        tmp.unlink()
    (out_dir / "settings.json").write_text(json.dumps({"supplier": SUPPLIER, **asdict(settings)}, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(description=f"Generate the synthetic CRM for {SUPPLIER}")
    p.add_argument("--companies", required=True)
    p.add_argument("--winners", required=True, help="supplier match output; auto-linked companies are flagged as award winners")
    p.add_argument("--lookup", default="data/reference/postcode_district_itl1.csv")
    p.add_argument("--out", default="data/work/crm")
    p.add_argument("--accounts", type=int, default=Settings.accounts)
    p.add_argument("--opportunities", type=int, default=Settings.opportunities)
    p.add_argument("--as-of", default=Settings.as_of, help="date the CRM snapshot is taken (normally the notice window end)")
    args = p.parse_args(argv)
    con = duckdb.connect()
    numbers = {r[0] for r in con.execute(
        f"select distinct company_number from '{args.winners}' where band = 'auto' and company_number is not null").fetchall()}
    settings = Settings(accounts=args.accounts, opportunities=args.opportunities, as_of=args.as_of)
    universe = load_universe(Path(args.companies), Path(args.lookup), numbers)
    tables = generate(universe, settings)
    write(tables, Path(args.out), settings)
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
