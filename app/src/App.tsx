import { useEffect, useRef, useState } from 'react'
import type { Dataset } from './lib/types'
import { loadDataset } from './lib/load'
import { Header, PAGES, type PageId, SyntheticBanner } from './components/Shell'
import { Overview } from './components/Overview'
import { Territories } from './components/Territories'
import { Reps } from './components/Reps'
import { Actions } from './components/Actions'
import { Health } from './components/Health'
import { YourList } from './components/YourList'
import { Method } from './components/Method'

function pageFromHash(hash: string): PageId {
  const id = hash.replace(/^#/, '')
  return (PAGES.find((p) => p.id === id)?.id ?? 'overview') as PageId
}

type State = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: Dataset }

export function App() {
  const [page, setPage] = useState<PageId>(() => pageFromHash(window.location.hash))
  const [state, setState] = useState<State>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const main = useRef<HTMLElement>(null)
  const first = useRef(true)

  useEffect(() => {
    const onHash = () => setPage(pageFromHash(window.location.hash))
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    let live = true
    setState({ status: 'loading' })
    loadDataset(import.meta.env.BASE_URL)
      .then((data) => live && setState({ status: 'ready', data }))
      .catch((e: Error) => live && setState({ status: 'error', message: e.message }))
    return () => {
      live = false
    }
  }, [attempt])

  useEffect(() => {
    const label = PAGES.find((p) => p.id === page)!.label
    document.title = `${label} · Market Atlas`
    if (first.current) first.current = false
    else main.current?.focus()
  }, [page])

  const data = state.status === 'ready' ? state.data : null
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Header summary={data?.summary ?? null} page={page} />
      <main id="main" className="app-main" ref={main} tabIndex={-1}>
        {data && <SyntheticBanner note={data.summary.synthetic_note} />}
        {state.status === 'loading' && <p className="empty">Loading the latest snapshot…</p>}
        {state.status === 'error' && (
          <div className="empty" role="alert">
            <p>The data couldn't be loaded ({state.message}).</p>
            <button type="button" className="button" onClick={() => setAttempt((a) => a + 1)}>
              Try again
            </button>
          </div>
        )}
        {data && page === 'overview' && <Overview data={data} />}
        {data && page === 'territories' && <Territories data={data} />}
        {data && page === 'reps' && <Reps data={data} />}
        {data && page === 'actions' && <Actions data={data} />}
        {data && page === 'health' && <Health data={data} />}
        {data && page === 'your-list' && <YourList data={data} />}
        {data && page === 'method' && <Method data={data} />}
      </main>
      <footer className="app-footer small muted">
        {data && (
          <p>
            Snapshot built{' '}
            {new Date(data.summary.generated_at).toLocaleString('en-GB', {
              day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'UTC',
            })}{' '}
            UTC.
          </p>
        )}
        <p>
          An independent project by Jay Neelanarayanan. Public data under the Open Government Licence v3.0; see Method for sources.{' '}
          <a href="https://github.com/jaygoneelz/market-atlas">Source code and method on GitHub</a>.
        </p>
      </footer>
    </>
  )
}
