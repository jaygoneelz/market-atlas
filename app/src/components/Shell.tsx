import type { ReactNode } from 'react'
import type { Summary } from '../lib/types'
import { date } from '../lib/format'

export const PAGES = [
  { id: 'overview', label: 'Overview' },
  { id: 'territories', label: 'Territories' },
  { id: 'reps', label: 'Rep priorities' },
  { id: 'actions', label: 'Proposed actions' },
  { id: 'health', label: 'Buyer data health' },
  { id: 'your-list', label: 'Check your list' },
  { id: 'method', label: 'Method' },
] as const

export type PageId = (typeof PAGES)[number]['id']

export function Header({ summary, page }: { summary: Summary | null; page: PageId }) {
  return (
    <header className="app-header">
      <div className="title-block">
        <div className="title-block__name">
          <h1>Market Atlas</h1>
          <p className="muted">UK public construction tenders and awards, joined to Companies House</p>
        </div>
        {summary && <SourceStatus summary={summary} />}
      </div>
      <nav aria-label="Pages" className="tabs">
        <ul>
          {PAGES.map((p) => (
            <li key={p.id}>
              <a href={`#${p.id}`} aria-current={p.id === page ? 'page' : undefined}>
                {p.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  )
}

function SourceStatus({ summary }: { summary: Summary }) {
  const sources = [
    ['Find a Tender', summary.sources.fts],
    ['Contracts Finder', summary.sources.cf],
  ] as const
  return (
    <dl className="title-block__status">
      <div>
        <dt>Notices</dt>
        <dd>
          {date(summary.window[0])} – {date(summary.window[1])}
        </dd>
      </div>
      {sources.map(([name, s]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>
            {s.stale ? <span className="flag flag--warning">stale since {date(s.last_ok)}</span> : s.last_ok ? `updated ${date(s.last_ok)}` : 'snapshot'}
          </dd>
        </div>
      ))}
    </dl>
  )
}

export function SyntheticBanner({ note }: { note: string }) {
  return (
    <p className="synthetic-banner" role="note">
      <strong>Synthetic CRM.</strong> {note} The supplier is fictional.
    </p>
  )
}

export function Badge({ children = 'synthetic' }: { children?: ReactNode }) {
  return <span className="badge">{children}</span>
}

export function Figure({ label, value, note, synthetic }: { label: string; value: ReactNode; note?: ReactNode; synthetic?: boolean }) {
  return (
    <div className="figure">
      <dt>
        {label} {synthetic && <Badge />}
      </dt>
      <dd>{value}</dd>
      {note && <dd className="figure__note">{note}</dd>}
    </div>
  )
}
