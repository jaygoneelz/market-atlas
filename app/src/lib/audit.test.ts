import { describe, expect, it } from 'vitest'
import fixture from './audit.fixture.json'
import { canonical, verifyChain } from './audit'
import type { AuditEntry } from './types'

const entries = fixture as AuditEntry[]

describe('audit chain written by the Python agent', () => {
  it('verifies in the browser', async () => {
    expect(await verifyChain(entries)).toEqual({ ok: true, entries: entries.length })
  })
  it('catches an edited entry', async () => {
    const edited = entries.map((e, i) => (i === 0 ? { ...e, reason: 'changed' } : e))
    expect(await verifyChain(edited)).toEqual({ ok: false, at: 1, problem: 'its contents changed after it was written' })
  })
  it('catches a removed entry', async () => {
    expect((await verifyChain(entries.slice(1))).ok).toBe(false)
  })
  it('canonical form sorts keys and keeps unicode', () => {
    expect(canonical({ b: 1, a: 'café', c: [true, null] })).toBe('{"a":"café","b":1,"c":[true,null]}')
  })
})
