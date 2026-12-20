import { useMemo, useState } from 'react'
import type { Dataset } from '../lib/types'
import { money, productLine } from '../lib/format'
import { Badge } from './Shell'
import { Flags } from './Flags'

export function Reps({ data }: { data: Dataset }) {
  const opps = useMemo(() => new Map(data.opportunities.map((o) => [o.opp_key, o])), [data])
  const withItems = useMemo(() => {
    const ids = new Set(data.reps.items.map((i) => i.rep_id))
    return data.reps.reps.filter((r) => ids.has(r.rep_id)).sort((a, b) => a.territory_id.localeCompare(b.territory_id) || a.name.localeCompare(b.name))
  }, [data])
  const [repId, setRepId] = useState(withItems[0]?.rep_id ?? '')
  const rep = data.reps.reps.find((r) => r.rep_id === repId)
  const items = data.reps.items.filter((i) => i.rep_id === repId)

  return (
    <section className="panel" aria-labelledby="reps-title">
      <h2 id="reps-title">
        This week's priorities <Badge />
      </h2>
      <p className="muted">
        Up to 10 items per rep, must-win first. An account's owner keeps its items wherever the work is; everything else rotates across the reps of
        the territory with most of its potential.
      </p>
      <div className="field">
        <label htmlFor="rep">Rep</label>
        <select id="rep" value={repId} onChange={(e) => setRepId(e.target.value)}>
          {withItems.map((r) => (
            <option key={r.rep_id} value={r.rep_id}>
              {r.territory_id} · {r.name} ({r.rep_id})
            </option>
          ))}
        </select>
      </div>
      {rep && (
        <p className="small muted">
          {rep.name} covers {rep.territory_id} with {rep.selling_hours_per_week} selling hours a week. Rep names are invented.
        </p>
      )}
      <ol className="priority-list">
        {items.map((i) => {
          const o = opps.get(i.opp_key)
          if (!o) return null
          return (
            <li key={i.opp_key} className="priority-item">
              <div className="priority-item__head">
                <span className="priority-item__rank" aria-hidden="true">
                  {i.priority}
                </span>
                <div>
                  <p className="priority-item__action">
                    {i.action}
                    {i.must_win && <span className="flag flag--warning">must-win</span>}
                  </p>
                  <h3>{o.notice_url ? <a href={o.notice_url}>{o.title}</a> : o.title}</h3>
                  <p className="small muted">
                    {o.buyer_name}
                    {o.company_name ? ` · winner ${o.company_name}` : ' · no award yet'} · {productLine(o.best_product_line)} · assigned by {i.why}
                  </p>
                </div>
              </div>
              <dl className="mini-figures">
                <div>
                  <dt>Value used</dt>
                  <dd>
                    {money(o.value_gbp)} <Flags opp={o} />
                  </dd>
                </div>
                <div>
                  <dt>p(win)</dt>
                  <dd>{o.p_win.toFixed(2)}</dd>
                </div>
                <div>
                  <dt>Score</dt>
                  <dd>{money(o.score)}</dd>
                </div>
              </dl>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
