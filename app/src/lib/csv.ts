/** Small RFC 4180 parser: quoted fields, escaped quotes, commas and newlines inside quotes. */
export function parseCsv(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = []
  let field = ''
  let quoted = false
  const src = text.replace(/^\uFEFF/, '')
  for (let i = 0; i < src.length; i++) {
    const ch = src[i]
    if (quoted) {
      if (ch === '"' && src[i + 1] === '"') {
        field += '"'
        i++
      } else if (ch === '"') quoted = false
      else field += ch
    } else if (ch === '"') quoted = true
    else if (ch === ',') {
      row.push(field)
      field = ''
    } else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && src[i + 1] === '\n') i++
      row.push(field)
      if (row.some((f) => f.trim())) rows.push(row)
      row = []
      field = ''
    } else field += ch
  }
  row.push(field)
  if (row.some((f) => f.trim())) rows.push(row)
  return rows
}

const NAME_HEADERS = ['company', 'company name', 'account', 'account name', 'customer', 'customer name', 'name', 'organisation']
const POSTCODE_HEADERS = ['postcode', 'post code', 'postal code', 'zip', 'billing postcode']

export type CustomerList = { rows: { name: string; postcode: string | null }[]; nameColumn: string; postcodeColumn: string | null }

export function readCustomerList(text: string): CustomerList {
  const [header, ...body] = parseCsv(text)
  if (!header) throw new Error('The file is empty.')
  const lower = header.map((h) => h.trim().toLowerCase())
  const nameIdx = NAME_HEADERS.map((h) => lower.indexOf(h)).find((i) => i >= 0)
  if (nameIdx === undefined) throw new Error('No company name column found. Name one column "Company" or "Account name".')
  const pcIdx = POSTCODE_HEADERS.map((h) => lower.indexOf(h)).find((i) => i >= 0)
  return {
    rows: body.map((r) => ({ name: (r[nameIdx] ?? '').trim(), postcode: pcIdx === undefined ? null : (r[pcIdx] ?? '').trim() || null }))
      .filter((r) => r.name),
    nameColumn: header[nameIdx]!.trim(),
    postcodeColumn: pcIdx === undefined ? null : header[pcIdx]!.trim(),
  }
}
