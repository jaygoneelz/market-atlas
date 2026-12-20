import type { AuditEntry } from './types'

const GENESIS = '0'.repeat(64)

/** Same canonical form as atlas.agent.audit.canonical: sorted keys, no spaces, unicode kept. */
export function canonical(value: unknown): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`
  const obj = value as Record<string, unknown>
  return `{${Object.keys(obj).sort().map((k) => `${JSON.stringify(k)}:${canonical(obj[k])}`).join(',')}}`
}

async function sha256(text: string): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

export type ChainCheck = { ok: true; entries: number } | { ok: false; at: number; problem: string }

export async function verifyChain(entries: AuditEntry[]): Promise<ChainCheck> {
  let prev = GENESIS
  for (const [i, e] of entries.entries()) {
    const { hash, ...body } = e
    if (e.prev_hash !== prev || e.seq !== i + 1) return { ok: false, at: i + 1, problem: 'the chain does not link' }
    if ((await sha256(canonical(body))) !== hash) return { ok: false, at: i + 1, problem: 'its contents changed after it was written' }
    prev = hash
  }
  return { ok: true, entries: entries.length }
}
