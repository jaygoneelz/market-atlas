import { describe, expect, it } from 'vitest'
import { bucket, byRegion, quantileBreaks } from './regions'
import { money, pct } from './format'

describe('regions', () => {
  it('rolls territories up to regions', () => {
    const r = byRegion([
      { territory_id: 'TLD-01', itl1: 'TLD', rep_count: 4, market_potential_gbp: 400, opportunities: 2, proposed_reps: 5, per_rep_now: 100, per_rep_proposed: 80 },
      { territory_id: 'TLD-02', itl1: 'TLD', rep_count: 6, market_potential_gbp: 200, opportunities: 1, proposed_reps: 5, per_rep_now: 33, per_rep_proposed: 40 },
    ])
    expect(r).toEqual([{ itl1: 'TLD', reps: 10, proposed: 10, potential: 600, perRep: 60, perRepProposed: 60 }])
  })
  it('buckets by quantile', () => {
    const breaks = quantileBreaks([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    expect(breaks).toEqual([3, 5, 7, 9])
    expect([1, 3, 4, 10].map((v) => bucket(v, breaks))).toEqual([0, 0, 1, 4])
  })
  it('formats money and shares', () => {
    expect([money(950), money(12_400), money(3_250_000), money(2_100_000_000), money(null)]).toEqual(['£950', '£12k', '£3.3m', '£2.10bn', '–'])
    expect(pct(0.508)).toBe('51%')
  })
})
