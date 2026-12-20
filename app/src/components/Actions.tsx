import { useEffect, useMemo, useState } from 'react'
import type { AuditEntry, Dataset, Proposal } from '../lib/types'
import { date, money, productLine } from '../lib/format'
import { type LocalDecision, readLocal, recordCommand, validate, writeLocal } from '../lib/decisions'
import { type ChainCheck, verifyChain } from '../lib/audit'
import { TableWrap } from './TableWrap'

const RULES: Record<Proposal['rule'], string> = {
  contact_winner: 'Contact winner',
  create_account: 'Create account',
  brief_tender: 'Brief on tender',
}

type Filter = 'pending' | 'approved' | 'rejected' | 'expired' | 'all'

export function Actions({ data }: { data: Dataset }) {
  const [filter, setFilter] = useState<Filter>('pending')
  const [local, setLocal] = useState<Record<string, LocalDecision>>(() => readLocal())
  const shown = data.proposals.filter((p) => filter === 'all' || p.status === filter)
  const counts = useMemo(() => {
    const c: Record<string, number> = { all: data.proposals.length }
    for (const p of data.proposals) c[p.status] = (c[p.status] ?? 0) + 1
    return c
  }, [data])

  const save = (d: LocalDecision) => {
    const next = { ...local, [d.id]: d }
    setLocal(next)
    writeLocal(next)
  }
  const undo = (id: string) => {
    const next = { ...local }
    delete next[id]
    setLocal(next)
    writeLocal(next)
  }

  return (
    <>
      <section className="panel" aria-labelledby="queue-title">
        <h2 id="queue-title">Proposed actions</h2>
        <p className="muted">
          Each morning the agent reads newly published notices, matches the companies to Companies House, scores them and proposes actions here. It
          never contacts anyone or changes the CRM: a person approves or rejects every proposal, and recorded decisions go into a hash-chained audit
          log.
        </p>
        <fieldset className="segmented">
          <legend className="visually-hidden">Show proposals</legend>
          {(['pending', 'approved', 'rejected', 'expired', 'all'] as const).map((f) => (
            <label key={f}>
              <input type="radio" name="filter" checked={filter === f} onChange={() => setFilter(f)} /> {f} ({counts[f] ?? 0})
            </label>
          ))}
        </fieldset>
        {shown.length === 0 ? (
          <p className="empty">Nothing {filter === 'all' ? '' : filter} right now.</p>
        ) : (
          <ul className="queue">
            {shown.map((p) => (
              <ProposalCard key={p.id} p={p} local={local[p.id]} onDecide={save} onUndo={undo} />
            ))}
          </ul>
        )}
      </section>
      <AuditLog entries={data.audit} proposals={data.proposals} />
    </>
  )
}

function ProposalCard({ p, local, onDecide, onUndo }: { p: Proposal; local?: LocalDecision; onDecide: (d: LocalDecision) => void; onUndo: (id: string) => void }) {
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const [error, setError] = useState<string | null>(null)
  const e = p.evidence
  const decide = (decision: 'approve' | 'reject') => {
    const problem = validate(decision, reason)
    if (problem) return setError(problem)
    onDecide({ id: p.id, decision, reason: reason.trim(), at: new Date().toISOString() })
    setRejecting(false)
    setError(null)
  }
  return (
    <li className="proposal" aria-labelledby={`p-${p.id}`}>
      <div className="proposal__head">
        <span className="proposal__rule">{RULES[p.rule]}</span>
        <span className="small muted">
          {p.rep_name ? `for ${p.rep_name}` : 'unassigned'} · proposed {date(p.created_at)}
          {p.status === 'pending' && ` · expires ${date(p.expires_at)}`}
        </span>
      </div>
      <p id={`p-${p.id}`} className="proposal__text">
        {p.text}
      </p>
      {p.flags.length > 0 && (
        <div className="flags">
          {p.flags.map((f) => (
            <span key={f} className={`flag ${f === 'verify match first' || f === 'confirm scope' ? 'flag--warning' : ''}`}>
              {f}
            </span>
          ))}
        </div>
      )}
      <dl className="mini-figures">
        <div>
          <dt>Value</dt>
          <dd>
            {money(e.value_gbp)} <span className="small muted">{e.value_status}</span>
          </dd>
        </div>
        <div>
          <dt>Materials potential</dt>
          <dd>{money(e.market_potential_gbp)}</dd>
        </div>
        <div>
          <dt>p(win)</dt>
          <dd>{e.p_win.toFixed(2)}</dd>
        </div>
        <div>
          <dt>Fit</dt>
          <dd>
            {e.relevance.toFixed(1)} <span className="small muted">{productLine(p.product_line)}</span>
          </dd>
        </div>
        {e.match_confidence != null && (
          <div>
            <dt>Match</dt>
            <dd>{e.match_confidence.toFixed(2)}</dd>
          </div>
        )}
      </dl>
      {e.notice_url && (
        <p className="small">
          <a href={e.notice_url}>Public notice</a>
        </p>
      )}
      {p.decision ? (
        <p className={`decision decision--${p.decision.decision}`}>
          {p.decision.decision === 'approve' ? 'Approved' : 'Rejected'} by {p.decision.by} on {date(p.decision.at)} (audit #{p.decision.seq})
          {p.decision.reason && `: ${p.decision.reason}`}
        </p>
      ) : p.status === 'expired' ? (
        <p className="decision">Expired without a decision.</p>
      ) : local ? (
        <div className="decision decision--local" role="status">
          <p>
            You {local.decision === 'approve' ? 'approved' : 'rejected'} this in this browser. To record it in the audit log, run:
          </p>
          <code className="command">{recordCommand(p.id, local.decision, local.reason)}</code>
          <button type="button" className="link" onClick={() => onUndo(p.id)}>
            Undo
          </button>
        </div>
      ) : (
        <div className="decide">
          {rejecting ? (
            <>
              <label htmlFor={`reason-${p.id}`}>Why reject it?</label>
              <input id={`reason-${p.id}`} value={reason} onChange={(ev) => setReason(ev.target.value)} aria-describedby={error ? `err-${p.id}` : undefined} />
              {error && (
                <p id={`err-${p.id}`} className="error">
                  {error}
                </p>
              )}
              <div className="decide__buttons">
                <button type="button" className="button button--danger" onClick={() => decide('reject')}>
                  Reject
                </button>
                <button type="button" className="button" onClick={() => setRejecting(false)}>
                  Cancel
                </button>
              </div>
            </>
          ) : (
            <div className="decide__buttons">
              <button type="button" className="button button--primary" onClick={() => decide('approve')}>
                Approve
              </button>
              <button type="button" className="button" onClick={() => setRejecting(true)}>
                Reject…
              </button>
            </div>
          )}
        </div>
      )}
    </li>
  )
}

function AuditLog({ entries, proposals }: { entries: AuditEntry[]; proposals: Proposal[] }) {
  const [check, setCheck] = useState<ChainCheck | null>(null)
  useEffect(() => {
    let live = true
    verifyChain(entries).then((c) => live && setCheck(c))
    return () => {
      live = false
    }
  }, [entries])
  const byId = new Map(proposals.map((p) => [p.id, p]))
  return (
    <section className="panel" aria-labelledby="audit-title">
      <h2 id="audit-title">Audit log</h2>
      <p className="muted" role="status">
        {check == null
          ? 'Checking the log…'
          : check.ok
            ? `${check.entries} recorded decision${check.entries === 1 ? '' : 's'}. Every entry links to the previous one by hash, and the chain checks out in this browser.`
            : `The log fails its check at entry ${check.at}: ${check.problem}.`}
      </p>
      {entries.length > 0 && (
        <TableWrap label="Recorded decisions, oldest first">
          <table>
            <caption>Recorded decisions, oldest first</caption>
            <thead>
              <tr>
                <th scope="col">#</th>
                <th scope="col">When</th>
                <th scope="col">Decision</th>
                <th scope="col">Proposal</th>
                <th scope="col">Reason</th>
                <th scope="col">By</th>
                <th scope="col">Hash</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((e) => (
                <tr key={e.seq}>
                  <td className="num">{e.seq}</td>
                  <td>{date(e.at)}</td>
                  <td>{e.decision}</td>
                  <td className="small">{byId.get(e.proposal_id)?.text ?? e.proposal_id}</td>
                  <td>{e.reason || '–'}</td>
                  <td>{e.by}</td>
                  <td className="mono small">{e.hash.slice(0, 12)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableWrap>
      )}
    </section>
  )
}
