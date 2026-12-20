// Decisions made in this browser before they are recorded in the audit log. Storage can be missing or full,
// so every read and write is guarded and the page keeps working from memory.
export type LocalDecision = { id: string; decision: 'approve' | 'reject'; reason: string; at: string }

const KEY = 'market-atlas:decisions'

export function readLocal(storage: Pick<Storage, 'getItem'> | undefined = safeStorage()): Record<string, LocalDecision> {
  try {
    const raw = storage?.getItem(KEY)
    const parsed = raw ? (JSON.parse(raw) as unknown) : {}
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, LocalDecision>) : {}
  } catch {
    return {}
  }
}

export function writeLocal(all: Record<string, LocalDecision>, storage: Pick<Storage, 'setItem'> | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, JSON.stringify(all))
  } catch {
    // private browsing or quota: decisions stay in memory for this visit
  }
}

export function validate(decision: 'approve' | 'reject', reason: string): string | null {
  return decision === 'reject' && !reason.trim() ? 'Give a reason for rejecting, so the next person knows why.' : null
}

export function recordCommand(id: string, decision: 'approve' | 'reject', reason: string): string {
  const quoted = reason.trim() ? ` --reason "${reason.trim().replace(/(["\\$`])/g, '\\$1')}"` : ''
  return `python -m atlas.agent.audit ${id} ${decision}${quoted}`
}

function safeStorage(): Storage | undefined {
  try {
    return typeof window === 'undefined' ? undefined : window.localStorage
  } catch {
    return undefined
  }
}
