import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import type { Dataset } from '../../app/src/lib/types'
import { account, explainScore, findMustWin, proposedActions, repPriorities, resolvePlace, searchOpportunities, territory, ToolInputError } from './tools'

const files = ['summary', 'opportunities', 'territories', 'reps', 'proposals', 'audit', 'health', 'winners']
const data = Object.fromEntries(
  files.map((f) => [f, JSON.parse(readFileSync(new URL(`../../app/public/data/${f}.json`, import.meta.url).pathname, 'utf8'))]),
) as unknown as Dataset

describe('resolvePlace', () => {
  it('reads towns, postcode areas and regions', () => {
    expect([...resolvePlace(data, 'Manchester').areas]).toContain('M')
    expect([...resolvePlace(data, 'm').areas]).toEqual(['M'])
    expect([...resolvePlace(data, 'North West').regions]).toEqual(['TLD'])
  })

  it('rejects places it does not know', () => {
    expect(() => resolvePlace(data, 'Atlantis')).toThrow(ToolInputError)
  })
})

describe('findMustWin', () => {
  it('returns only must-win items by default', () => {
    const r = findMustWin(data, { limit: 100 })
    expect(r.matches).toBe(data.summary.must_win.count)
    expect(r.items.every((i) => i.must_win_rank != null)).toBe(true)
  })

  it('keeps only awards whose winner has no CRM contact', () => {
    const r = findMustWin(data, { scope: 'all', withoutCrmContact: true, limit: 100 })
    expect(r.matches).toBeGreaterThan(0)
    expect(r.items.every((i) => i.kind === 'award' && (!i.winner_in_crm || i.crm_contacts === 0))).toBe(true)
  })

  it('matches a town on the project postcode', () => {
    const r = findMustWin(data, { place: 'Manchester', scope: 'all', limit: 100 })
    expect(r.items.every((i) => i.postcode_area === 'M')).toBe(true)
  })

  it('offers the nearest items when no must-win item matches', () => {
    const r = findMustWin(data, { place: 'Manchester', withoutCrmContact: true })
    if (r.matches === 0) expect('nearest_outside_must_win' in r).toBe(true)
  })
})

describe('other tools', () => {
  it('searches by text and kind', () => {
    const r = searchOpportunities(data, { query: 'school', kind: 'tender' })
    expect(r.items.every((i) => i.kind === 'tender')).toBe(true)
  })

  it('explains a score with parts that multiply back to it', () => {
    const o = data.opportunities[0]!
    const e = explainScore(data, { opportunity: o.opp_key })
    // p(win) is exported to 4 decimal places, so allow 0.1%
    const product = e.value_gbp! * e.materials_share! * e.p_win! * e.relevance
    expect(Math.abs(product - o.score) / o.score).toBeLessThan(0.001)
  })

  it('finds an account and its opportunities', () => {
    const w = data.winners[0]!
    const r = account(data, { company: w.company_number })
    expect(r.matches).toBe(1)
  })

  it('lists territories for a region and rejects unknown ids', () => {
    expect(territory(data, { region: 'North West' }).territories.every((t) => t.itl1 === 'TLD')).toBe(true)
    expect(() => territory(data, { territory: 'XX-99' })).toThrow(ToolInputError)
  })

  it('gives a rep up to ten priorities', () => {
    const r = repPriorities(data, { rep: data.reps.reps[0]!.rep_id })
    expect(r.reps[0]!.priorities.length).toBeLessThanOrEqual(10)
  })

  it('filters proposals by status', () => {
    expect(proposedActions(data, { status: 'pending', limit: 100 }).proposals.every((p) => p.status === 'pending')).toBe(true)
  })
})
