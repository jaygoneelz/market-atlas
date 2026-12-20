import type { Winner } from './types'

/** A made-up customer list for trying the check: some real winners typed the way a rep might, plus invented firms. */
export function sampleCustomerCsv(winners: Winner[]): string {
  const picked = winners.filter((_, i) => i % 9 === 3).slice(0, 40)
  const typed = picked.map((w, i) => {
    let name = w.name.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase())
    if (i % 3 === 0) name = name.replace(/ Limited$/, ' Ltd')
    if (i % 4 === 1) name = name.replace(/ Limited$/, '')
    const postcode = i % 5 === 2 ? '' : (w.postcode ?? '')
    return [name, postcode]
  })
  const invented = [['Hollins Joinery', 'LS9 8AB'], ['Pickering & Daughters Roofing', ''], ['Northfold Groundworks Ltd', 'BD3 9QA']]
  const rows = [['Company', 'Postcode'], ...typed, ...invented]
  return rows.map((r) => r.map((f) => (/[",\n]/.test(f) ? `"${f.replace(/"/g, '""')}"` : f)).join(',')).join('\n')
}
