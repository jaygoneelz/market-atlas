import { useState } from 'react'
import type { Dataset } from '../lib/types'
import { pct } from '../lib/format'
import { TableWrap } from './TableWrap'

type Key = 'data_health_score' | 'notices' | 'share_with_value' | 'share_suppliers_with_id'

export function Health({ data }: { data: Dataset }) {
  const [sort, setSort] = useState<Key>('data_health_score')
  const [query, setQuery] = useState('')
  const asc = sort !== 'notices'
  const rows = data.health
    .filter((b) => b.buyer_name.toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a, b) => {
      const x = a[sort] ?? (asc ? 2 : -1)
      const y = b[sort] ?? (asc ? 2 : -1)
      return asc ? x - y : y - x
    })
    .slice(0, 200)
  const header = (key: Key, label: string) => (
    <th scope="col" className="num" aria-sort={sort === key ? (asc ? 'ascending' : 'descending') : undefined}>
      <button type="button" className="link" onClick={() => setSort(key)}>
        {label}
      </button>
    </th>
  )
  return (
    <section className="panel" aria-labelledby="health-title">
      <h2 id="health-title">Buyer data health</h2>
      <p className="muted">
        How complete each buyer's published notices are in this window: the share with a value, with a region that can be placed, and with
        suppliers that carry a Companies House number. It measures what was published, not how well a buyer runs its procurement. Buyers with at
        least 3 notices.
      </p>
      <div className="field">
        <label htmlFor="buyer-q">Find a buyer</label>
        <input id="buyer-q" type="search" value={query} onChange={(e) => setQuery(e.target.value)} />
      </div>
      <TableWrap label="Buyers by data health">
        <table>
          <caption>Buyers, sorted by {sort === 'notices' ? 'notices (most first)' : 'lowest first'}; up to 200 shown</caption>
          <thead>
            <tr>
              <th scope="col">Buyer</th>
              {header('notices', 'Notices')}
              {header('share_with_value', 'With value')}
              <th scope="col" className="num">Located</th>
              {header('share_suppliers_with_id', 'Supplier ids')}
              <th scope="col" className="num">Median lag (days)</th>
              {header('data_health_score', 'Score')}
            </tr>
          </thead>
          <tbody>
            {rows.map((b) => (
              <tr key={b.buyer_name}>
                <th scope="row">{b.buyer_name}</th>
                <td className="num">{b.notices}</td>
                <td className="num">{pct(b.share_with_value)}</td>
                <td className="num">{pct(b.share_located)}</td>
                <td className="num">{pct(b.share_suppliers_with_id)}</td>
                <td className="num">{b.median_publication_lag_days ?? '–'}</td>
                <td className="num">{b.data_health_score == null ? '–' : b.data_health_score.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableWrap>
    </section>
  )
}
