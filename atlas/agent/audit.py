"""Approve or reject a proposal. Decisions go into a hash-chained log, so any edit to an earlier line is detectable."""
import argparse
import getpass
import hashlib
import json
from pathlib import Path

from atlas.agent.state import now_iso

GENESIS = "0" * 64


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class AuditError(ValueError):
    pass


def verify(entries: list[dict]) -> None:
    prev = GENESIS
    for i, e in enumerate(entries):
        body = {k: v for k, v in e.items() if k != "hash"}
        if e.get("prev_hash") != prev or e.get("seq") != i + 1:
            raise AuditError(f"audit log broken at entry {i + 1}: chain does not link")
        if sha(canonical(body)) != e.get("hash"):
            raise AuditError(f"audit log broken at entry {i + 1}: contents changed after it was written")
        prev = e["hash"]


def decide(state_dir: Path, proposal_id: str, decision: str, reason: str, by: str) -> dict:
    if decision not in ("approve", "reject"):
        raise AuditError("decision must be approve or reject")
    if decision == "reject" and not reason.strip():
        raise AuditError("a rejection needs a reason")
    proposals = {p["id"]: p for p in read_jsonl(state_dir / "proposals.jsonl")}
    if proposal_id not in proposals:
        raise AuditError(f"no proposal {proposal_id}")
    log_path = state_dir / "audit.jsonl"
    entries = read_jsonl(log_path)
    verify(entries)
    if any(e["proposal_id"] == proposal_id for e in entries):
        raise AuditError(f"proposal {proposal_id} has already been decided")
    body = {
        "seq": len(entries) + 1,
        "at": now_iso(),
        "proposal_id": proposal_id,
        "proposal_hash": sha(canonical(proposals[proposal_id])),
        "decision": decision,
        "reason": reason.strip(),
        "by": by,
        "prev_hash": entries[-1]["hash"] if entries else GENESIS,
    }
    entry = body | {"hash": sha(canonical(body))}
    with log_path.open("a") as fh:
        fh.write(canonical(entry) + "\n")
    return entry


def main(argv=None):
    p = argparse.ArgumentParser(description="Approve or reject a proposed action")
    p.add_argument("proposal_id")
    p.add_argument("decision", choices=["approve", "reject"])
    p.add_argument("--reason", default="")
    p.add_argument("--by", default=None)
    p.add_argument("--state", default="data/agent")
    args = p.parse_args(argv)
    try:
        entry = decide(Path(args.state), args.proposal_id, args.decision, args.reason, args.by or getpass.getuser())
    except AuditError as e:
        raise SystemExit(f"not recorded: {e}")
    done = {"approve": "approved", "reject": "rejected"}[entry["decision"]]
    print(f"{done} {entry['proposal_id']} (audit #{entry['seq']})")


if __name__ == "__main__":
    main()
