import type { Opportunity } from '../lib/types'

export function Flags({ opp }: { opp: Pick<Opportunity, 'value_status' | 'is_framework' | 'value_check'> }) {
  const flags = [
    opp.value_status === 'estimated' && 'estimated',
    opp.is_framework && 'framework',
    opp.value_check && 'confirm scope',
  ].filter(Boolean) as string[]
  if (!flags.length) return null
  return (
    <div className="flags">
      {flags.map((f) => (
        <span key={f} className={`flag ${f === 'confirm scope' ? 'flag--warning' : ''}`}>
          {f}
        </span>
      ))}
    </div>
  )
}
