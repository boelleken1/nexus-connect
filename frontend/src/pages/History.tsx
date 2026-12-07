import { useEffect, useState } from 'react'
import { Search } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import type { Broadcast } from '../lib/types'
import { Empty, ErrorBox, Panel, STATUSES, STATUS_LABEL, Spinner, StatusBadge, TypeBadge, deliveryNote, fmt } from '../lib/ui'

interface Page { items: Broadcast[]; total: number }

export default function History() {
  const { can } = useAuth()
  const { servers, broadcasts } = useLive()
  const [actionError, setActionError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const broadcaster = can('broadcaster')

  const act = async (id: string, fn: () => Promise<unknown>) => {
    setBusyId(id)
    setActionError(null)
    try {
      await fn()
    } catch (e) {
      setActionError(errText(e))
    } finally {
      setBusyId(null)
    }
  }
  const [q, setQ] = useState('')
  const [serverId, setServerId] = useState('')
  const [status, setStatus] = useState('')
  const [senderId, setSenderId] = useState('')
  const [sort, setSort] = useState<'desc' | 'asc'>('desc')
  const [page, setPage] = useState(1)
  const [data, setData] = useState<Page>({ items: [], total: 0 })
  const [senders, setSenders] = useState<{ id: string; name: string }[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const pageSize = 25

  useEffect(() => {
    api.get<{ id: string; name: string }[]>('/api/history/senders').then(setSenders).catch(() => undefined)
  }, [])

  useEffect(() => {
    const t = window.setTimeout(async () => {
      setLoading(true)
      const p = new URLSearchParams({ sort, page: String(page), pageSize: String(pageSize) })
      if (q) p.set('q', q)
      if (serverId) p.set('serverId', serverId)
      if (status) p.set('status', status)
      if (senderId) p.set('senderId', senderId)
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
  }, [q, serverId, status, senderId, sort, page, broadcasts])

  const pages = Math.max(1, Math.ceil(data.total / pageSize))
  const change = (fn: () => void) => { fn(); setPage(1) }

  return (
    <div className="space-y-6">
      <div>
        <h1>History</h1>
        <p className="muted">Every broadcast with its real delivery status.</p>
      </div>

      <Panel>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search size={15} className="absolute left-3 top-3 text-zinc-500" />
            <input className="input pl-9" placeholder="Search messages" aria-label="Search messages" value={q} onChange={(e) => change(() => setQ(e.target.value))} />
          </div>
          <select className="input" aria-label="Server" value={serverId} onChange={(e) => change(() => setServerId(e.target.value))}>
            <option value="">All servers</option>
            {servers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <select className="input" aria-label="Status" value={status} onChange={(e) => change(() => setStatus(e.target.value))}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABEL[s]}</option>)}
          </select>
          <select className="input" aria-label="Sender" value={senderId} onChange={(e) => change(() => setSenderId(e.target.value))}>
            <option value="">All senders</option>
            {senders.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </div>
      </Panel>

      {error && <ErrorBox message={error} />}
      {actionError && <ErrorBox message={actionError} />}

      <Panel className="overflow-hidden !p-0">
        {loading && data.items.length === 0 ? (
          <div className="p-4"><Spinner /></div>
        ) : data.items.length === 0 ? (
          <Empty title="No broadcasts found" hint="Try clearing a filter." />
        ) : (
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-[860px] text-left text-sm">
              <thead className="border-b border-line text-zinc-400">
                <tr>
                  <th className="p-3 font-medium">Message</th>
                  <th className="p-3 font-medium">Server</th>
                  <th className="p-3 font-medium">Sender</th>
                  <th className="p-3 font-medium">Status</th>
                  <th className="p-3 font-medium">
                    <button className="hover:text-white" onClick={() => setSort(sort === 'desc' ? 'asc' : 'desc')}>Created {sort === 'desc' ? '↓' : '↑'}</button>
                  </th>
                  <th className="p-3 font-medium">Sent</th>
                  {broadcaster && <th className="p-3 font-medium"><span className="sr-only">Actions</span></th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.items.map((b) => (
                  <tr key={b.id} className="align-top">
                    <td className="max-w-xs p-3">
                      <p className="break-words text-zinc-100">{b.message}</p>
                      <div className="mt-1"><TypeBadge type={b.type} /></div>
                    </td>
                    <td className="p-3 text-zinc-300">{b.serverName}</td>
                    <td className="p-3 text-zinc-300">{b.senderName}</td>
                    <td className="p-3">
                      <StatusBadge status={b.status} />
                      {b.statusDetail && b.status !== 'sent' && <p className="muted mt-1 max-w-[14rem]">{b.statusDetail}</p>}
                      {deliveryNote(b) && <p className="muted mt-1">{deliveryNote(b)}</p>}
                    </td>
                    <td className="whitespace-nowrap p-3 text-zinc-400">{fmt(b.createdAt)}</td>
                    <td className="whitespace-nowrap p-3 text-zinc-400">{fmt(b.sentAt)}</td>
                    {broadcaster && (
                      <td className="p-3">
                        <div className="flex flex-col items-start gap-1">
                          {(b.status === 'draft' || b.status === 'pending' || b.status === 'failed' || b.status === 'cancelled') && (
                            <button className="btn !px-3 !py-1" disabled={busyId === b.id} onClick={() => void act(b.id, () => api.post(`/api/broadcasts/${b.id}/send`))}>
                              {b.status === 'failed' || b.status === 'cancelled' ? 'Retry' : b.status === 'draft' ? 'Send' : 'Send now'}
                            </button>
                          )}
                          {(b.status === 'pending' || b.status === 'countdown' || b.status === 'prepared') && (
                            <button className="btn-danger !px-3 !py-1" disabled={busyId === b.id} onClick={() => void act(b.id, () => api.post(`/api/broadcasts/${b.id}/cancel`))}>
                              Cancel
                            </button>
                          )}
                          {(b.status === 'draft' || b.status === 'cancelled') && (
                            <button className="btn-danger !px-3 !py-1" disabled={busyId === b.id} onClick={() => void act(b.id, () => api.del(`/api/broadcasts/${b.id}`))}>
                              Remove
                            </button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <div className="flex items-center justify-between">
        <p className="muted">{data.total} broadcasts</p>
        <div className="flex items-center gap-2">
          <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="muted">{page} / {pages}</span>
          <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      </div>
    </div>
  )
}
