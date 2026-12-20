import type { Territory } from './types'

export type RegionStat = { itl1: string; reps: number; proposed: number; potential: number; perRep: number; perRepProposed: number }

export function byRegion(territories: Territory[]): RegionStat[] {
  const acc = new Map<string, RegionStat>()
  for (const t of territories) {
    const r = acc.get(t.itl1) ?? { itl1: t.itl1, reps: 0, proposed: 0, potential: 0, perRep: 0, perRepProposed: 0 }
    r.reps += t.rep_count
    r.proposed += t.proposed_reps
    r.potential += t.market_potential_gbp
    acc.set(t.itl1, r)
  }
  return [...acc.values()].map((r) => ({ ...r, perRep: r.potential / r.reps, perRepProposed: r.potential / r.proposed }))
}

// Sequential single-hue blue ramp, light to dark (5 steps), matching the app's accent colour
export const RAMP = ['#e7eef8', '#b9cde8', '#84a9d6', '#4a72b0', '#1f4e8c']

export function bucket(value: number, breaks: number[]): number {
  let i = 0
  while (i < breaks.length && value > breaks[i]!) i++
  return i
}

/** Quantile breaks so each colour step holds a similar number of regions. */
export function quantileBreaks(values: number[], steps = RAMP.length): number[] {
  const sorted = [...values].sort((a, b) => a - b)
  return Array.from({ length: steps - 1 }, (_, i) => sorted[Math.floor(((i + 1) * sorted.length) / steps)] ?? 0)
}
