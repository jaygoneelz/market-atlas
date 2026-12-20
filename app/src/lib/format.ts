export function money(v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return '–'
  const a = Math.abs(v)
  if (a >= 1e9) return `£${(v / 1e9).toFixed(2)}bn`
  if (a >= 1e6) return `£${(v / 1e6).toFixed(1)}m`
  if (a >= 1e3) return `£${Math.round(v / 1e3).toLocaleString('en-GB')}k`
  return `£${Math.round(v).toLocaleString('en-GB')}`
}

export function pct(v: number | null | undefined, digits = 0): string {
  return v == null || Number.isNaN(v) ? '–' : `${(v * 100).toFixed(digits)}%`
}

export function count(v: number): string {
  return v.toLocaleString('en-GB')
}

export function date(iso: string | null | undefined): string {
  if (!iso) return '–'
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
}

const LINES: Record<string, string> = {
  roofing_cladding: 'Roofing & cladding',
  drainage_groundworks: 'Drainage & groundworks',
  insulation: 'Insulation',
  concrete_aggregates: 'Concrete & aggregates',
  timber_joinery: 'Timber & joinery',
  several: 'Several lines',
}

export function productLine(code: string | null | undefined): string {
  return code ? (LINES[code] ?? code) : '–'
}
