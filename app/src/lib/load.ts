import type { Dataset } from './types'

const FILES = ['summary', 'opportunities', 'territories', 'reps', 'proposals', 'audit', 'health', 'winners'] as const

export async function loadDataset(base: string, fetcher: typeof fetch = fetch): Promise<Dataset> {
  const parts = await Promise.all(
    FILES.map(async (name) => {
      const res = await fetcher(`${base}data/${name}.json`)
      if (!res.ok) throw new Error(`${name}.json: HTTP ${res.status}`)
      return [name, await res.json()] as const
    }),
  )
  return Object.fromEntries(parts) as unknown as Dataset
}
