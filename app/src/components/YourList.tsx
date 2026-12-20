import { useMemo, useState } from 'react'
import type { Dataset } from '../lib/types'
import { count, money } from '../lib/format'
import { readCustomerList, type CustomerList } from '../lib/csv'
import { matchList, type MatchResult } from '../lib/match'
import { sampleCustomerCsv } from '../lib/sample'
import { TableWrap } from './TableWrap'

const MAX_BYTES = 5_000_000

export function YourList({ data }: { data: Dataset }) {
  const [list, setList] = useState<CustomerList | null>(null)
  const [source, setSource] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [region, setRegion] = useState('all')
  const candidates = useMemo(() => data.winners.map((w) => ({ id: w.company_number, name: w.name, postcode: w.postcode })), [data])
  const results: MatchResult[] = useMemo(() => (list ? matchList(list.rows, candidates) : []), [list, candidates])

  const load = (text: string, name: string) => {
    try {
      setList(readCustomerList(text))
      setSource(name)
      setError(null)
    } catch (e) {
      setList(null)
      setError((e as Error).message)
    }
  }
  const onFile = async (file: File | undefined) => {
    if (!file) return
    if (file.size > MAX_BYTES) return setError('That file is over 5 MB. Export just the company name and postcode columns.')
    load(await file.text(), file.name)
  }

  const matchedIds = new Set(results.filter((r) => r.band !== 'no_match').map((r) => r.best!.id))
  const missing = data.winners
    .filter((w) => !matchedIds.has(w.company_number) && (region === 'all' || w.itl1 === region))
    .sort((a, b) => (b.awarded_value_gbp ?? 0) - (a.awarded_value_gbp ?? 0))
  const regions = [...new Set(data.winners.map((w) => w.itl1).filter(Boolean))] as string[]
  const tally = (band: MatchResult['band']) => results.filter((r) => r.band === band).length

  return (
    <section className="panel" aria-labelledby="list-title">
      <h2 id="list-title">Check your customer list against who is winning</h2>
      <p className="muted">
        Upload a CSV with a company name column (and a postcode column if you have one). It is matched in this browser against the{' '}
        {count(data.winners.length)} companies that won public construction work in the window, with the same matching rules as the pipeline. The
        file never leaves your computer.
      </p>
      <div className="upload">
        <label htmlFor="csv" className="button">
          Choose a CSV
        </label>
        <input id="csv" type="file" accept=".csv,text/csv" className="visually-hidden" onChange={(e) => onFile(e.target.files?.[0])} />
        <button type="button" className="button" onClick={() => load(sampleCustomerCsv(data.winners), 'sample list (made up)')}>
          Try a made-up sample list
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {list && (
        <div role="status">
          <p>
            <strong>{source}</strong>: {count(list.rows.length)} companies read from “{list.nameColumn}”
            {list.postcodeColumn ? ` and “${list.postcodeColumn}”` : ', no postcode column (matches will be less certain)'}. Matched:{' '}
            {count(tally('auto'))} confidently, {count(tally('review'))} worth checking, {count(tally('no_match'))} not among this window's winners.
          </p>
        </div>
      )}
      {list && (
        <>
          <h3>Your companies that won work</h3>
          <TableWrap label="Rows from your list matched to an award winner">
            <table>
              <caption>Rows from your list matched to an award winner</caption>
              <thead>
                <tr>
                  <th scope="col">Your list</th>
                  <th scope="col">Matched company</th>
                  <th scope="col" className="num">Confidence</th>
                  <th scope="col">Check?</th>
                </tr>
              </thead>
              <tbody>
                {results
                  .filter((r) => r.band !== 'no_match')
                  .map((r) => (
                    <tr key={r.rowIndex}>
                      <td>{list.rows[r.rowIndex]!.name}</td>
                      <td>{r.best!.name}</td>
                      <td className="num">{r.confidence.toFixed(2)}</td>
                      <td>{r.band === 'review' ? <span className="flag flag--warning">check</span> : ''}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </TableWrap>
          <h3>Winners not on your list</h3>
          <div className="field">
            <label htmlFor="region">Region</label>
            <select id="region" value={region} onChange={(e) => setRegion(e.target.value)}>
              <option value="all">All regions</option>
              {regions.sort().map((r) => (
                <option key={r} value={r}>
                  {data.summary.regions[r]}
                </option>
              ))}
            </select>
          </div>
          <TableWrap label="Award winners with no match in your list, largest attributed value first (top 50)">
            <table>
              <caption>Award winners with no match in your list, largest attributed value first (top 50)</caption>
              <thead>
                <tr>
                  <th scope="col">Company</th>
                  <th scope="col">Registered office region</th>
                  <th scope="col" className="num">Awards</th>
                  <th scope="col" className="num">Attributed value</th>
                </tr>
              </thead>
              <tbody>
                {missing.slice(0, 50).map((w) => (
                  <tr key={w.company_number}>
                    <td>{w.name}</td>
                    <td>{w.itl1 ? data.summary.regions[w.itl1] : '–'}</td>
                    <td className="num">{w.awards}</td>
                    <td className="num">{money(w.awarded_value_gbp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableWrap>
        </>
      )}
    </section>
  )
}
