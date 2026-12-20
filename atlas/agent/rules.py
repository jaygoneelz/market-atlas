"""Turn scored opportunities into proposed actions. Proposals only: nothing here contacts anyone or edits the CRM."""
import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta

CONTACT_MIN_RELEVANCE = 0.5
BRIEF_MIN_RELEVANCE = 0.7
BRIEF_MIN_VALUE = 250_000
NEW_ACCOUNT_SCORE_QUANTILE = 0.9
MATCH_VERIFY_BELOW = 0.90
MAX_PER_REP_PER_DAY = 5
EXPIRES_AFTER_DAYS = 14


@dataclass
class Candidate:
    kind: str
    ocid: str
    company_number: str | None
    company_name: str | None
    in_crm: bool
    title: str
    buyer_name: str
    itl1: str | None
    product_line: str | None
    value_gbp: float
    value_status: str
    market_potential_gbp: float
    p_win: float
    relevance: float
    score: float
    match_confidence: float | None
    notice_url: str | None
    tender_deadline: str | None
    rep_id: str | None
    territory_id: str | None
    past_winners: list[str]
    is_framework: bool = False
    value_check: bool = False

    def __post_init__(self):
        # notice titles often carry stray spaces and line breaks
        self.title = " ".join(self.title.split())
        self.buyer_name = " ".join(self.buyer_name.split())
        if self.company_name:
            self.company_name = " ".join(self.company_name.split())


def proposal_id(rule: str, ocid: str, company: str | None) -> str:
    return hashlib.sha1(f"{rule}|{ocid}|{company or ''}".encode()).hexdigest()[:12]


def money(v: float) -> str:
    return f"£{v / 1e6:,.1f}m" if v >= 1e6 else f"£{v / 1e3:,.0f}k"


def propose(c: Candidate, new_account_threshold: float) -> dict | None:
    if c.kind == "award" and c.in_crm and c.relevance >= CONTACT_MIN_RELEVANCE:
        rule = "contact_winner"
        text = (f"Contact {c.company_name} about {c.title} (awarded by {c.buyer_name}); "
                f"estimated materials potential {money(c.market_potential_gbp)}")
    elif c.kind == "award" and not c.in_crm and c.score >= new_account_threshold:
        rule = "create_account"
        text = (f"Create a CRM account for {c.company_name} and assign it: they won {c.title} "
                f"from {c.buyer_name}, estimated materials potential {money(c.market_potential_gbp)}")
    elif c.kind == "tender" and c.relevance >= BRIEF_MIN_RELEVANCE and c.value_gbp >= BRIEF_MIN_VALUE:
        rule = "brief_tender"
        winners = ", ".join(c.past_winners[:3]) if c.past_winners else "none seen in this window"
        closes = f", closes {datetime.fromisoformat(c.tender_deadline[:10]):%-d %b %Y}" if c.tender_deadline else ""
        text = (f"Brief: {c.buyer_name} is tendering {c.title}{closes}. "
                f"Past winners from this buyer: {winners}")
    else:
        return None
    flags = []
    if c.match_confidence is not None and c.match_confidence < MATCH_VERIFY_BELOW:
        flags.append("verify match first")
    if c.value_status == "estimated":
        flags.append("value estimated")
    if c.is_framework:
        flags.append("framework value")
    if c.value_check:
        flags.append("confirm scope")
    return {
        "id": proposal_id(rule, c.ocid, c.company_number),
        "rule": rule,
        "text": text,
        "flags": flags,
        "kind": c.kind,
        "ocid": c.ocid,
        "company_number": c.company_number,
        "company_name": c.company_name,
        "title": c.title,
        "buyer_name": c.buyer_name,
        "itl1": c.itl1,
        "product_line": c.product_line,
        "rep_id": c.rep_id,
        "territory_id": c.territory_id,
        "evidence": {
            "notice_url": c.notice_url,
            "value_gbp": round(c.value_gbp, 2),
            "value_status": c.value_status,
            "market_potential_gbp": round(c.market_potential_gbp, 2),
            "p_win": round(c.p_win, 4),
            "relevance": c.relevance,
            "score": round(c.score, 2),
            "match_confidence": c.match_confidence,
        },
    }


def select(candidates: list[Candidate], existing_ids: set[str], new_account_threshold: float,
           now: datetime) -> tuple[list[dict], dict[str, int]]:
    """New proposals for this run, best first, at most MAX_PER_REP_PER_DAY per rep."""
    counts = {"considered": len(candidates), "no_rule": 0, "already_proposed": 0, "capped": 0}
    per_rep: dict[str, int] = {}
    out = []
    for c in sorted(candidates, key=lambda c: (-c.score, c.ocid, c.company_number or "")):
        p = propose(c, new_account_threshold)
        if p is None:
            counts["no_rule"] += 1
            continue
        if p["id"] in existing_ids or any(q["id"] == p["id"] for q in out):
            counts["already_proposed"] += 1
            continue
        key = c.rep_id or "unassigned"
        if per_rep.get(key, 0) >= MAX_PER_REP_PER_DAY:
            counts["capped"] += 1
            continue
        per_rep[key] = per_rep.get(key, 0) + 1
        p["created_at"] = now.isoformat(timespec="seconds")
        p["expires_at"] = (now + timedelta(days=EXPIRES_AFTER_DAYS)).isoformat(timespec="seconds")
        out.append(p)
    counts["proposed"] = len(out)
    return out, counts


def status_of(p: dict, decisions: dict[str, dict], now: datetime) -> str:
    if p["id"] in decisions:
        return decisions[p["id"]]["decision"] + ("d" if decisions[p["id"]]["decision"] == "approve" else "ed")
    if datetime.fromisoformat(p["expires_at"]) < now:
        return "expired"
    return "pending"
