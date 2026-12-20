import { useMemo, useState } from 'react'
import regions from '../data/regions.json'
import type { Dataset } from '../lib/types'
import { count, money } from '../lib/format'
import { RAMP, bucket, byRegion, quantileBreaks } from '../lib/regions'
import { TableWrap } from './TableWrap'
import { Badge } from './Shell'

export function Territories({ data }: { data: Dataset }) {
  const stats = useMemo(() => byRegion(data.territories.territories), [data])
  const [view, setView] = useState<'now' | 'proposed'>('now')
  const [selected, setSelected] = useState<string | null>(null)
  const value = (itl1: string) => {
    const r = stats.find((s) => s.itl1 === itl1)
    return r ? (view === 'now' ? r.perRep : r.perRepProposed) : null
  }
  const values = stats.map((s) => (view === 'now' ? s.perRep : s.perRepProposed))
  const breaks = quantileBreaks(values)
  const names = data.summary.regions
  const terr = data.territories.territories.filter((t) => !selected || t.itl1 === selected)
  const rb = data.summary.rebalance

  return (
    <>
      <section className="panel" aria-labelledby="terr-title">
        <h2 id="terr-title">
          Market potential per rep <Badge>reps synthetic</Badge>
        </h2>
        <p className="muted">
          Potential comes from real notices (value × materials share × product fit). Headcount is the fictional supplier's. The proposed move keeps
          300 reps, at least 2 per territory, and changes no team by more than half: potential per rep goes from{' '}
          {rb.max_min_potential_per_rep.before.toFixed(0)}× to {rb.max_min_potential_per_rep.after.toFixed(0)}× between the best- and worst-served
          territories.
        </p>
        <p className="muted small">
          Three months of public-sector notices is a thin base for moving people; one large framework can swing a territory.
        </p>
        <fieldset className="segmented">
          <legend className="visually-hidden">Headcount to show</legend>
          <label>
            <input type="radio" name="view" checked={view === 'now'} onChange={() => setView('now')} /> Current reps
          </label>
          <label>
            <input type="radio" name="view" checked={view === 'proposed'} onChange={() => setView('proposed')} /> Proposed reps
          </label>
        </fieldset>
        <div className="map-layout">
          <figure className="map">
            <svg viewBox={`0 0 ${regions.width} ${regions.height}`} role="img" aria-labelledby="map-desc">
              <title id="map-desc">UK regions shaded by market potential per rep; the table lists the same figures.</title>
              {regions.regions.map((r) => {
                const v = value(r.code)
                const fill = v == null ? '#f1f3f6' : RAMP[bucket(v, breaks)]
                return (
                  <path
                    key={r.code}
                    d={r.d}
                    fill={fill}
                    stroke={selected === r.code ? '#14202e' : '#7d8794'}
                    strokeWidth={selected === r.code ? 2 : 0.7}
                    onClick={() => setSelected(selected === r.code ? null : r.code)}
                  >
                    <title>{`${names[r.code] ?? r.name}: ${v == null ? 'no territories' : money(v)} per rep`}</title>
                  </path>
                )
              })}
            </svg>
            <figcaption className="small muted">
              <span className="legend" aria-hidden="true">
                {RAMP.map((c) => (
                  <span key={c} style={{ background: c }} />
                ))}
              </span>
              Lighter = less potential per rep. Boundaries: ONS ITL1 (OGL). Northern Ireland has no territory in this CRM.
            </figcaption>
          </figure>
          <TableWrap label="Market potential by region">
            <table>
              <caption>By region{selected ? `: territories in ${names[selected]}` : ''}</caption>
              <thead>
                <tr>
                  <th scope="col">Region</th>
                  <th scope="col" className="num">Reps now</th>
                  <th scope="col" className="num">Proposed</th>
                  <th scope="col" className="num">Potential</th>
                  <th scope="col" className="num">Per rep now</th>
                  <th scope="col" className="num">Per rep proposed</th>
                </tr>
              </thead>
              <tbody>
                {[...stats]
                  .sort((a, b) => b.perRep - a.perRep)
                  .map((r) => (
                    <tr key={r.itl1} className={selected === r.itl1 ? 'is-selected' : undefined}>
                      <th scope="row">
                        <button type="button" className="link" aria-pressed={selected === r.itl1} onClick={() => setSelected(selected === r.itl1 ? null : r.itl1)}>
                          {names[r.itl1]}
                        </button>
                      </th>
                      <td className="num">{r.reps}</td>
                      <td className="num">
                        {r.proposed} <span className="muted small">({r.proposed - r.reps >= 0 ? '+' : ''}{r.proposed - r.reps})</span>
                      </td>
                      <td className="num">{money(r.potential)}</td>
                      <td className="num">{money(r.perRep)}</td>
                      <td className="num">{money(r.perRepProposed)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </TableWrap>
        </div>
      </section>

      <section className="panel" aria-labelledby="terr-list-title">
        <h2 id="terr-list-title">{selected ? `Territories in ${names[selected]}` : 'All territories'}</h2>
        <TableWrap label="Territory potential and headcount">
          <table>
            <caption>Territory potential and headcount</caption>
            <thead>
              <tr>
                <th scope="col">Territory</th>
                <th scope="col">Postcode areas</th>
                <th scope="col" className="num">Opportunities</th>
                <th scope="col" className="num">Reps now → proposed</th>
                <th scope="col" className="num">Per rep now</th>
                <th scope="col" className="num">Per rep proposed</th>
              </tr>
            </thead>
            <tbody>
              {terr.map((t) => (
                <tr key={t.territory_id}>
                  <th scope="row">{t.territory_id}</th>
                  <td className="small">
                    {data.territories.areas
                      .filter((a) => a.territory_id === t.territory_id)
                      .map((a) => `${a.postcode_area}${data.territories.area_names[a.postcode_area] ? ` (${data.territories.area_names[a.postcode_area]})` : ''}`)
                      .join(', ')}
                  </td>
                  <td className="num">{count(Math.round(t.opportunities))}</td>
                  <td className="num">
                    {t.rep_count} → {t.proposed_reps}
                  </td>
                  <td className="num">{money(t.per_rep_now)}</td>
                  <td className="num">{money(t.per_rep_proposed)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableWrap>
      </section>
    </>
  )
}
