import type { Opportunity } from '../lib/types'
import { money, productLine } from '../lib/format'
import { Flags } from './Flags'
import { TableWrap } from './TableWrap'

export function OpportunityTable({ rows, caption, showRank = false }: { rows: Opportunity[]; caption: string; showRank?: boolean }) {
  return (
    <TableWrap label={caption}>
      <table>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {showRank && <th scope="col">#</th>}
            <th scope="col">Project</th>
            <th scope="col">Winner or stage</th>
            <th scope="col">Product line</th>
            <th scope="col" className="num">Value used</th>
            <th scope="col" className="num">p(win)</th>
            <th scope="col" className="num">Score</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((o) => (
            <tr key={o.opp_key}>
              {showRank && <td className="num">{o.must_win_rank}</td>}
              <td>
                {o.notice_url ? <a href={o.notice_url}>{o.title}</a> : o.title}
                <div className="small muted">{o.buyer_name}</div>
              </td>
              <td>
                {o.kind === 'award' ? (
                  <>
                    {o.company_name ?? o.company_number}
                    <div className="small muted">{o.in_crm ? 'in CRM' : 'not in CRM'}</div>
                  </>
                ) : (
                  <span className="muted">no award yet</span>
                )}
              </td>
              <td>{productLine(o.best_product_line)}</td>
              <td className="num">
                {money(o.value_gbp)}
                <Flags opp={o} />
              </td>
              <td className="num">{o.p_win.toFixed(2)}</td>
              <td className="num">{money(o.score)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  )
}
