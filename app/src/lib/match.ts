// A port of atlas/matching (normalise.py and score.py). Parity tests pin it to the Python outputs.

const LEGAL_SUFFIXES = [
  'public limited company', 'limited liability partnership', 'community interest company',
  'limited', 'ltd', 'plc', 'llp', 'lp', 'cic', 'co', 'company', 'uk', '(uk)', 'group', 'holdings', 'the',
]
const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const SUFFIX_RE = new RegExp(`\\b(${[...LEGAL_SUFFIXES].sort((a, b) => b.length - a.length).map(escape).join('|')})\\b`, 'g')
const TRADING_AS = /\b(t\/a|ta|trading as)\b.*$/
const REPLACEMENTS: [RegExp, string][] = [
  [/&/g, ' and '], [/\+/g, ' and '], [/\bbldg\b/g, 'building'], [/\bconstr\b/g, 'construction'],
  [/\bsvcs?\b/g, 'services'], [/\bcontractors?\b/g, 'contractors'], [/\bbros\b/g, 'brothers'],
]

export function normaliseName(name: string | null | undefined): string | null {
  if (!name) return null
  let s = name.normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase()
  s = s.replace(TRADING_AS, '')
  for (const [pat, rep] of REPLACEMENTS) s = s.replace(pat, rep)
  s = s.replace(/[^a-z0-9 ]+/g, ' ')
  s = s.replace(SUFFIX_RE, ' ')
  s = s.replace(/\s+/g, ' ').trim()
  s = s.replace(/\b([a-z])\s(?=[a-z]\b)/g, '$1')
  return s || null
}

export function normalisePostcode(raw: string | null | undefined): string | null {
  if (!raw) return null
  const s = raw.toUpperCase().replace(/[^A-Z0-9]/g, '')
  if (s.length < 5) return null
  const m = /^([A-Z]{1,2}[0-9][0-9A-Z]?)([0-9][A-Z]{2})$/.exec(s)
  return m ? `${m[1]} ${m[2]}` : null
}

function lcsLength(a: string, b: string): number {
  if (!a.length || !b.length) return 0
  let prev = new Array<number>(b.length + 1).fill(0)
  for (let i = 1; i <= a.length; i++) {
    const cur = new Array<number>(b.length + 1).fill(0)
    for (let j = 1; j <= b.length; j++) {
      cur[j] = a[i - 1] === b[j - 1] ? prev[j - 1]! + 1 : Math.max(prev[j]!, cur[j - 1]!)
    }
    prev = cur
  }
  return prev[b.length]!
}

/** rapidfuzz fuzz.ratio: normalised Indel similarity, 0-100. */
export function ratio(a: string, b: string): number {
  if (!a.length && !b.length) return 100
  return (200 * lcsLength(a, b)) / (a.length + b.length)
}

/** rapidfuzz fuzz.token_set_ratio. */
export function tokenSetRatio(a: string, b: string): number {
  const ta = new Set(a.split(/\s+/).filter(Boolean))
  const tb = new Set(b.split(/\s+/).filter(Boolean))
  if (!ta.size || !tb.size) return 0
  const inter = [...ta].filter((t) => tb.has(t)).sort()
  const diffAB = [...ta].filter((t) => !tb.has(t)).sort()
  const diffBA = [...tb].filter((t) => !ta.has(t)).sort()
  if (inter.length && (!diffAB.length || !diffBA.length)) return 100
  const sect = inter.join(' ')
  const ab = diffAB.join(' ')
  const ba = diffBA.join(' ')
  const sectAB = sect ? `${sect} ${ab}` : ab
  const sectBA = sect ? `${sect} ${ba}` : ba
  const scores = [ratio(sectAB, sectBA)]
  if (sect) {
    // the intersection on its own versus each side, as rapidfuzz computes it from lengths
    const sl = sect.length
    scores.push((200 * sl) / (2 * sl + 1 + ab.length), (200 * sl) / (2 * sl + 1 + ba.length))
  }
  return Math.max(...scores)
}

export function jaroWinkler(a: string, b: string, prefixWeight = 0.1): number {
  if (a === b) return 1
  if (!a.length || !b.length) return 0
  const window = Math.max(0, Math.floor(Math.max(a.length, b.length) / 2) - 1)
  const aMatch = new Array<boolean>(a.length).fill(false)
  const bMatch = new Array<boolean>(b.length).fill(false)
  let matches = 0
  for (let i = 0; i < a.length; i++) {
    const lo = Math.max(0, i - window)
    const hi = Math.min(i + window + 1, b.length)
    for (let j = lo; j < hi; j++) {
      if (!bMatch[j] && a[i] === b[j]) {
        aMatch[i] = bMatch[j] = true
        matches++
        break
      }
    }
  }
  if (!matches) return 0
  let t = 0
  let k = 0
  for (let i = 0; i < a.length; i++) {
    if (!aMatch[i]) continue
    while (!bMatch[k]) k++
    if (a[i] !== b[k]) t++
    k++
  }
  // rapidfuzz halves the transposition count with integer division
  const jaro = (matches / a.length + matches / b.length + (matches - Math.floor(t / 2)) / matches) / 3
  if (jaro <= 0.7) return jaro
  let prefix = 0
  while (prefix < Math.min(4, a.length, b.length) && a[prefix] === b[prefix]) prefix++
  return jaro + prefix * prefixWeight * (1 - jaro)
}

export function nameSimilarity(a: string | null, b: string | null): number {
  if (!a || !b) return 0
  return (0.5 * tokenSetRatio(a, b)) / 100 + 0.5 * jaroWinkler(a, b)
}

const area = (district: string) => /^[A-Z]+/.exec(district)?.[0] ?? district

export function postcodeScore(a: string | null, b: string | null): number | null {
  if (!a || !b) return null
  if (a === b) return 1
  const da = a.split(' ')[0]!
  const db = b.split(' ')[0]!
  if (da === db) return 0.7
  return area(da) === area(db) ? 0.3 : 0
}

export const AUTO_LINK = 0.9
export const REVIEW = 0.7

export function confidence(nameA: string | null, nameB: string | null, pcA: string | null, pcB: string | null): number {
  const ns = nameSimilarity(nameA, nameB)
  const ps = postcodeScore(pcA, pcB)
  const c = ps == null ? ns * 0.92 : 0.7 * ns + 0.3 * ps
  return Math.round(c * 10000) / 10000
}

export type Candidate = { id: string; name: string; postcode: string | null }
export type MatchResult = { rowIndex: number; best: Candidate | null; confidence: number; band: 'auto' | 'review' | 'no_match' }

type Indexed = Candidate & { norm: string; pc: string | null }

const STOP = new Set(['and', 'of', 'services', 'construction', 'building', 'builders', 'contractors', 'civil', 'engineering',
  'developments', 'property', 'properties', 'maintenance', 'projects', 'solutions', 'uk', 'london'])

function blockKeys(norm: string, pc: string | null): string[] {
  const tokens = norm.split(' ').filter((t) => t.length > 1)
  const first = tokens.find((t) => !STOP.has(t)) ?? tokens[0]
  const keys = first ? [`t:${first}`, `p:${first.slice(0, 5)}`] : []
  if (pc) keys.push(`pc:${pc}`)
  return keys
}

/** Matches a customer list against a candidate set (award winners) in the browser. Nothing leaves the page. */
export function matchList(rows: { name: string; postcode?: string | null }[], candidates: Candidate[]): MatchResult[] {
  const index = new Map<string, Indexed[]>()
  for (const c of candidates) {
    const norm = normaliseName(c.name)
    if (!norm) continue
    const item: Indexed = { ...c, norm, pc: normalisePostcode(c.postcode) }
    for (const key of blockKeys(norm, item.pc)) {
      const list = index.get(key)
      if (list) list.push(item)
      else index.set(key, [item])
    }
  }
  return rows.map((row, rowIndex) => {
    const norm = normaliseName(row.name)
    const pc = normalisePostcode(row.postcode ?? null)
    if (!norm) return { rowIndex, best: null, confidence: 0, band: 'no_match' as const }
    const seen = new Set<string>()
    let best: Indexed | null = null
    let top = -1
    let second = -1
    for (const key of blockKeys(norm, pc)) {
      for (const c of index.get(key) ?? []) {
        if (seen.has(c.id)) continue
        seen.add(c.id)
        const conf = confidence(norm, c.norm, pc, c.pc)
        if (conf > top) {
          second = top
          top = conf
          best = c
        } else if (conf > second) second = conf
      }
    }
    const ambiguous = second >= 0 && top - second < 0.02
    const band = top < REVIEW ? 'no_match' : top >= AUTO_LINK && !ambiguous ? 'auto' : 'review'
    return {
      rowIndex,
      best: band === 'no_match' || !best ? null : { id: best.id, name: best.name, postcode: best.postcode },
      confidence: Math.max(top, 0),
      band,
    }
  })
}
