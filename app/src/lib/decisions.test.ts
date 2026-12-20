import { describe, expect, it } from 'vitest'
import { readLocal, recordCommand, validate, writeLocal } from './decisions'

describe('local decisions', () => {
  it('round-trips through storage and survives broken storage', () => {
    const store: Record<string, string> = {}
    const storage = { getItem: (k: string) => store[k] ?? null, setItem: (k: string, v: string) => void (store[k] = v) }
    writeLocal({ a: { id: 'a', decision: 'approve', reason: '', at: 'now' } }, storage)
    expect(readLocal(storage).a?.decision).toBe('approve')
    expect(readLocal({ getItem: () => '{not json' })).toEqual({})
    expect(() => writeLocal({}, { setItem: () => { throw new Error('quota') } })).not.toThrow()
  })
  it('needs a reason to reject', () => {
    expect(validate('reject', '  ')).toMatch(/reason/)
    expect(validate('approve', '')).toBeNull()
  })
  it('builds a shell-safe record command', () => {
    expect(recordCommand('abc', 'reject', 'Says "no" for $5')).toBe('python -m atlas.agent.audit abc reject --reason "Says \\"no\\" for \\$5"')
    expect(recordCommand('abc', 'approve', '')).toBe('python -m atlas.agent.audit abc approve')
  })
})
