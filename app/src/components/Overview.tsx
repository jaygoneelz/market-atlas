import type { Dataset } from '../lib/types'
import { count, date, money, pct } from '../lib/format'
import { TableWrap } from './TableWrap'
import { Badge, Figure } from './Shell'
import { OpportunityTable } from './OpportunityTable'

const IMPACT_LABELS: Record<string, string> = {
  items_worked: 'Priority items worked',
  new_pipeline_gbp: 'New pipeline (not already covered by the CRM)',
  expected_revenue_gbp: 'Expected value of materials packages',
  fte_needed: 'Rep FTE needed to work them',
  fte_freed_by_closing_stale: 'Rep FTE freed by closing stale opportunities',
}

export function Overview({ data }: { data: Dataset }) {
  const s = data.summary
  const mustWin = data.opportunities.filter((o) => o.must_win_rank != null).sort((a, b) => a.must_win_rank! - b.must_win_rank!)
  const rb = s.rebalance
  return (
    <>
      <section className="lead" aria-labelledby="lead-title">
        <h2 id="lead-title" className="lead__headline">
          {s.must_win.count} opportunities hold {pct(s.must_win.score_share)} of the weighted score in these notices
        </h2>
        <dl className="figures">
          <Figure label="Projects in window" value={count(s.projects)} note={`${count(s.opportunities)} scorable opportunities`} />
          <Figure label="Market potential" value={money(s.market_potential_gbp)} note="value × materials share × product fit" />
          <Figure
            label="Award winners in the CRM"
            value={pct(s.coverage.in_crm / s.coverage.winners)}
            note={`${count(s.coverage.winners - s.coverage.in_crm)} of ${count(s.coverage.winners)} missing${s.coverage.crm_as_of ? `; CRM fixed ${date(s.coverage.crm_as_of).replace(/ \d{4}$/, '')}` : ''}`}
            synthetic
          />
          <Figure
            label="Supplier matching"
            value={pct(s.match_eval.auto_correct / s.match_eval.auto_links, 1)}
            note={`of automatic links right in a blind test on ${count(s.match_eval.suppliers)} suppliers`}
          />
          <Figure
            label="Potential per rep, best vs worst territory"
            value={`${rb.max_min_potential_per_rep.before.toFixed(0)}× → ${rb.max_min_potential_per_rep.after.toFixed(0)}×`}
            note={`moving ${rb.reps_moved.after} reps, same headcount`}
            synthetic
          />
          <Figure label="Proposed actions waiting" value={count(s.proposals.pending)} note={<a href="#actions">Review the queue</a>} />
        </dl>
      </section>

      <section aria-labelledby="mw-title" className="panel">
        <h2 id="mw-title">Must-win list</h2>
        <p className="muted">
          The smallest set holding half of total score. Score = potential × p(win) × product fit; win rates come from the synthetic CRM.
        </p>
        <OpportunityTable rows={mustWin} caption="Must-win opportunities, highest score first" showRank />
      </section>

      <section aria-labelledby="impact-title" className="panel">
        <h2 id="impact-title">
          If the priority lists are worked <Badge />
        </h2>
        <p className="muted">Expected values for one notice window, not a forecast. Assumptions for each case are in the decision pack.</p>
        <TableWrap label="Impact under cautious, central and optimistic assumptions">
          <table>
            <caption>Impact under cautious, central and optimistic assumptions</caption>
            <thead>
              <tr>
                <th scope="col">Result</th>
                <th scope="col" className="num">Cautious</th>
                <th scope="col" className="num">Central</th>
                <th scope="col" className="num">Optimistic</th>
              </tr>
            </thead>
            <tbody>
              {s.impact.map((r) => {
                const f = (v: number) => (r.metric.endsWith('gbp') ? money(v) : v.toFixed(1))
                return (
                  <tr key={r.metric}>
                    <th scope="row">{IMPACT_LABELS[r.metric] ?? r.metric}</th>
                    <td className="num">{f(r.cautious)}</td>
                    <td className="num">{f(r.central)}</td>
                    <td className="num">{f(r.optimistic)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </TableWrap>
      </section>
    </>
  )
}
