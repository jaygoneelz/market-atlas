# Market-scanning agent — design

The rest of the project exists to feed this agent and to show what it does. Each morning it reads newly published UK public construction notices, works out which companies they concern, scores them, and puts proposed sales actions in a queue. It never contacts anyone. A person approves or rejects every proposal, and each decision is logged.

## Loop

```
06:17 UTC daily (GitHub Actions cron, also runnable by hand)
 1. fetch      FTS + Contracts Finder since last high-water mark (cursor paging, Retry-After / 403 back-off)
 2. validate   schema + sanity checks per source; on failure keep last good snapshot, mark source "stale"
 3. filter     construction notices (CPV 45*, plus a short list of related codes)
 4. dedupe     same process across both sources (ocid, else buyer + title + value)
 5. resolve    buyer and supplier parties → Account (GB-COH id exact, else fuzzy name + postcode with confidence)
 6. score      potential × p_win × relevance (same formula as the batch pipeline, shared code)
 7. propose    apply rules below, attach evidence, write ProposedActions (status "pending")
 8. publish    data/snapshots/{date}.json + status.json, commit, Pages rebuilds
```

## Rules (each proposal says which rule fired and why)

| Trigger | Proposed action | Owner |
|---|---|---|
| Award to an Account that's in the CRM, relevance ≥ 0.5 | "Contact {account} about {project} (awarded {date}); estimated materials potential £{z}" | Account owner rep |
| Award to an Account **not** in the CRM, score in top decile | "Create CRM account for {account} and assign to {rep}; won {project}, potential £{z}" (closes a coverage gap) | Territory lead rep |
| New tender, relevance ≥ 0.7, value ≥ threshold | "Brief {rep}: {buyer} tendering {project}, closes {deadline}; past winners from this buyer: {accounts}" | Territory rep |
| Planning or market-engagement notice | "Watch: {buyer} planning {project}" (low priority, no rep task) | Queue only |

Each proposal also carries:

- **Guardrails:** match confidence below 0.90 is shown as "verify match first". There's a cap of 5 new proposals per rep per day. Proposals for the same rule, project and account are de-duplicated by hash. Pending items expire after 14 days.
- **Evidence:** a link to the public notice, the score breakdown, and the match confidence.

## Approval and audit

- **Web app queue:** Approve and Reject buttons with a required reason on reject. In the public demo, decisions are kept in the browser and exportable, and the page says so.
- **Canonical audit log:** `python -m atlas.agent.approve <id> approve|reject --reason "…"`, or a manual GitHub workflow with the same inputs, appends to `audit/log.jsonl` (who, when, decision, reason, proposal hash). Git history makes the log tamper-evident.
- This mirrors the "stage edits as proposals for human review" pattern in ontology platforms. Agent writes are proposals, and only a person's action applies them.

## Failure handling

- A source that errors, times out, returns a changed schema, or returns zero rows on a weekday is marked stale.
- The run still publishes, using the last good snapshot for that source.
- The app shows when each source was last refreshed successfully.
- The run fails loudly only if **all** sources fail. That way a temporary outage on one site doesn't wipe the queue.

## LLM use

Version 1 is deterministic: rules plus templated text, free to run and fully testable. An optional step could draft a fuller outreach note with an LLM, but any hosted LLM API costs money, so it stays off unless I decide to pay for it.

## Tests

- Recorded API fixtures cover a normal day, an empty day, 429 with Retry-After, 503, a malformed page, and a changed field name.
- Idempotency: running twice on the same day yields the same proposals.
- Snapshot fallback works.
- The rules fire on hand-built cases.
- The approve CLI appends exactly one audit line.

## What it measures

Proposals per day, approval rate, time to decision, share of proposals that close a CRM coverage gap, and sampled match precision. All of these are reported from the logs, not estimated.
