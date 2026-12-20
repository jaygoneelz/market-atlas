# Market-scanning agent — design

The rest of the project exists to feed this agent and to show what it does. Each morning it reads newly published UK public construction notices, works out which companies they concern, scores them, and puts proposed sales actions in a queue. It never contacts anyone. A person approves or rejects every proposal, and each decision is logged.

## Loop

```
06:17 UTC daily (GitHub Actions cron, also runnable by hand)
 1. fetch      FTS (weekly windows) + Contracts Finder (daily windows, re-asked in halves if cut off) since the
               last high-water mark; Retry-After and 403 back-off
 2. check      a source that errors or returns no pages is marked "stale" and its last good data kept;
               an empty weekday is noted
 3. filter     construction notices (any CPV 45 code on the tender or its items)
 4. dedupe     each release once (ocid + release id); a Contracts Finder copy of a Find a Tender notice
               is matched on buyer + title
 5. resolve    buyer and supplier parties → Account (GB-COH id exact, else fuzzy name + postcode with confidence)
 6. score      potential × p_win × relevance (same formula as the batch pipeline, shared code)
 7. propose    apply rules below, attach evidence, write ProposedActions (status "pending")
 8. publish    app/public/data/*.json, build the web app, deploy to GitHub Pages
 9. save state  fetched notices, proposals and the decision log go back to the "agent-state" release asset
```

## Rules (each proposal says which rule fired and why)

| Trigger | Proposed action | Owner |
|---|---|---|
| Award to an Account that's in the CRM, relevance ≥ 0.5 | "Contact {account} about {project} (awarded {date}); estimated materials potential £{z}" | Account owner rep |
| Award to an Account **not** in the CRM, score in top decile | "Create CRM account for {account} and assign to {rep}; won {project}, potential £{z}" (closes a coverage gap) | Territory lead rep |
| New tender, relevance ≥ 0.7, value ≥ threshold | "Brief {rep}: {buyer} tendering {project}, closes {deadline}; past winners from this buyer: {accounts}" | Territory rep |

A fourth rule for planning and market-engagement notices ("watch this buyer") was in the first design. It isn't built: Find a Tender's planning notices rarely carry a value or a location, so the proposal would have nothing to act on.

Each proposal also carries:

- **Guardrails:** match confidence below 0.90 is shown as "verify match first". There's a cap of 5 new proposals per rep per day. Proposals for the same rule, project and account are de-duplicated by hash. Pending items expire after 14 days.
- **Evidence:** a link to the public notice, the score breakdown, and the match confidence.

## Approval and audit

- **Web app queue:** Approve and Reject buttons, with a required reason on reject. The site is static, so a click is kept in that browser only and the page says so. It then shows the exact command that records the decision for real.
- **The decision log:** `python -m atlas.agent.audit <id> approve|reject --reason "…"`, or the `decide` workflow with the same inputs (who = the GitHub user who ran it), appends one line to `audit.jsonl`: who, when, decision, reason, a hash of the proposal and the hash of the previous line. Changing or deleting any earlier line breaks the chain. The Actions page re-checks the chain in the browser with WebCrypto, and a test edits a line to prove the check fails. A reject without a reason, an unknown id and a second decision on the same proposal are refused.
- **No commits from the bot.** I'm the only author on this repo, so the scheduled job never commits. Its state lives in one asset on a release called `agent-state` and is downloaded at the start of each run and uploaded at the end. Both workflows share one concurrency group, so a decision and a daily run never write the state at the same time.
- This mirrors the "stage edits as proposals for human review" pattern in ontology platforms. Agent writes are proposals, and only a person's action applies them.

## Failure handling

- A source that errors or times out (after retries and back-off) is marked stale. One that returns nothing on a weekday is noted in the run log but not marked stale, since quiet days happen.
- The run still publishes, using the last good snapshot for that source.
- The app shows when each source was last refreshed successfully.
- The run fails loudly only if **all** sources fail. That way a temporary outage on one site doesn't wipe the queue.
- If the saved state can't be read (anything other than "no state yet"), the run stops instead of starting over, so a GitHub hiccup can't replace the decision log with an empty one.

## LLM use

Version 1 is deterministic: rules plus templated text, free to run and fully testable. An optional step could draft a fuller outreach note with an LLM, but any hosted LLM API costs money, so it stays off unless I decide to pay for it.

## Tests

- Fetching: next-link paging, construction filter, 429 with Retry-After, Contracts Finder's 403 back-off, per-source URL parameters (`tests/test_ocds.py`).
- Fallback: a source returning 503 is marked stale, keeps its high-water mark and leaves no partial file; an empty weekday is noted but not stale; old files are pruned (`tests/test_agent.py`).
- Rules on hand-built cases: contact, create account (top decile only), tender brief (value and fit), flags, per-rep cap, de-duplication against earlier proposals, expiry.
- Decision log: chaining, tamper detection, reason required on reject, no second decision.
- Idempotency checked by running twice on the same notices: the second run proposed nothing new (37 considered, 10 already proposed, 0 new).

## What it measures

Proposals per day, approval rate, time to decision, share of proposals that close a CRM coverage gap, and sampled match precision. All of these are reported from the logs, not estimated.
