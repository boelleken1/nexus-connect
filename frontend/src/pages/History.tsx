import { useEffect, useState } from 'react'
import { Search } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useLive } from '../lib/live'
import type { Broadcast } from '../lib/types'
<<<<<<< HEAD
import { Empty, ErrorBox, Panel, STATUSES, STATUS_LABEL, SkeletonRows, StatusBadge, deliveryNote, fmt } from '../lib/ui'
=======
import { Empty, ErrorBox, Panel, STATUSES, STATUS_LABEL, Spinner, StatusBadge, deliveryNote, fmt } from '../lib/ui'
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

interface Page {
  items: Broadcast[]
  total: number
}

const PAGE_SIZE = 25

export default function History() {
  const { broadcasts } = useLive()
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [data, setData] = useState<Page>({ items: [], total: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const t = window.setTimeout(async () => {
      setLoading(true)
      const p = new URLSearchParams({ page: String(page), pageSize: String(PAGE_SIZE) })
      if (q) p.set('q', q)
      if (status) p.set('status', status)
      try {
        setData(await api.get<Page>(`/api/history?${p}`))
        setError(null)
      } catch (e) {
        setError(errText(e))
      } finally {
        setLoading(false)
      }
    }, 250)
    return () => window.clearTimeout(t)
  }, [q, status, page, broadcasts])

  const pages = Math.max(1, Math.ceil(data.total / PAGE_SIZE))

  return (
    <div className="space-y-6">
      <div>
        <h1>History</h1>
        <p className="muted">Everything the team has run.</p>
      </div>
      {error && <ErrorBox message={error} />}
      <Panel>
        <div className="mb-4 flex flex-wrap gap-3">
          <div className="relative min-w-0 flex-1 basis-56">
            <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input className="input !pl-9" placeholder="Search messages" aria-label="Search messages" value={q} onChange={(e) => { setQ(e.target.value); setPage(1) }} maxLength={100} />
          </div>
<<<<<<< HEAD
        </div>
        <div className="mb-4 flex flex-wrap gap-2" role="group" aria-label="Filter by status">
          {['', ...STATUSES].map((s) => (
            <button key={s || 'all'} type="button" className="chip" aria-pressed={status === s} onClick={() => { setStatus(s); setPage(1) }}>
              {s ? STATUS_LABEL[s as keyof typeof STATUS_LABEL] : 'All'}
            </button>
          ))}
        </div>
        {loading && data.items.length === 0 ? (
          <SkeletonRows rows={5} />
=======
          <select className="input !w-auto min-w-0" aria-label="Status" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}
          </select>
        </div>
        {loading && data.items.length === 0 ? (
          <Spinner />
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        ) : data.items.length === 0 ? (
          <Empty title="Nothing here" hint="Broadcasts you run will show up in this list." />
        ) : (
          <ul className="divide-y divide-line">
<<<<<<< HEAD
            {data.items.map((b, i) => (
              <li key={b.id} className="slide-in flex flex-wrap items-start justify-between gap-2 py-3" style={{ ['--i' as string]: Math.min(i, 8) }}>
=======
            {data.items.map((b) => (
              <li key={b.id} className="flex flex-wrap items-start justify-between gap-2 py-3">
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
                <div className="min-w-0 flex-1">
                  <p className="break-words text-sm text-fg">{b.message}</p>
                  <p className="muted break-words text-xs">
                    {b.senderName}, {fmt(b.createdAt)}
                    {deliveryNote(b) ? `, ${deliveryNote(b)}` : ''}
                  </p>
                  {b.status === 'failed' && b.statusDetail && <p className="mt-1 break-words text-xs text-blood">{b.statusDetail}</p>}
                </div>
                <StatusBadge status={b.status} />
              </li>
            ))}
          </ul>
        )}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-sm text-muted">
          <span>{data.total} total</span>
          <span className="flex items-center gap-2">
            <button className="btn !px-3 !py-1" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <span>{page} / {pages}</span>
            <button className="btn !px-3 !py-1" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
          </span>
        </div>
      </Panel>
    </div>
  )
}
