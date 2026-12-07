import { FormEvent, useState } from 'react'
import { Pencil, Plug, Plus, Trash2, Unplug } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import type { Delivery, Server } from '../lib/types'
import { Empty, ErrorBox, Modal, Notice, Panel, ServerBadge, Spinner, fmt, timeAgo } from '../lib/ui'

interface Form {
  name: string
  ehRef: string
  maxPlayers: number
  delivery: Delivery
  commandTemplate: string
}

const EMPTY: Form = { name: '', ehRef: '', maxPlayers: 40, delivery: 'integration', commandTemplate: '' }

export default function Servers() {
  const { can } = useAuth()
  const { servers, loading, error, refresh } = useLive()
  const [editing, setEditing] = useState<Server | 'new' | null>(null)
  const [form, setForm] = useState<Form>(EMPTY)
  const [busy, setBusy] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [formErr, setFormErr] = useState<string | null>(null)
  const [removing, setRemoving] = useState<Server | null>(null)
  const admin = can('admin')

  const run = async (key: string, fn: () => Promise<unknown>) => {
    setBusy(key)
    setErr(null)
    try {
      await fn()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(null)
    }
  }

  const open = (target: Server | 'new') => {
    setFormErr(null)
    setEditing(target)
    setForm(
      target === 'new'
        ? EMPTY
        : {
            name: target.name,
            ehRef: target.ehRef ?? '',
            maxPlayers: target.maxPlayers,
            delivery: target.delivery,
            commandTemplate: target.commandTemplate ?? '',
          },
    )
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy('form')
    setFormErr(null)
    try {
      const body = {
        name: form.name,
        ehRef: form.ehRef || null,
        maxPlayers: form.maxPlayers,
        delivery: form.delivery,
        commandTemplate: form.delivery === 'agent' ? form.commandTemplate : null,
      }
      if (editing === 'new') await api.post('/api/servers', body)
      else if (editing) await api.patch(`/api/servers/${editing.id}`, body)
      setEditing(null)
      await refresh()
    } catch (e2) {
      setFormErr(errText(e2))
    } finally {
      setBusy(null)
    }
  }

  const set = <K extends keyof Form>(key: K, value: Form[K]) => setForm((f) => ({ ...f, [key]: value }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1>Servers</h1>
          <p className="muted">Emergency Hamburg private servers you can access.</p>
        </div>
        {admin && <button className="btn-primary" onClick={() => open('new')}><Plus size={16} /> Add server</button>}
      </div>

      {error && <ErrorBox message={error} />}
      {err && <ErrorBox message={err} />}
      {loading && <Spinner />}

      {!loading && servers.length === 0 && (
        <Panel><Empty title="No servers" hint={admin ? 'Add your first private server to start broadcasting.' : 'An admin has not given you access to any server yet.'} /></Panel>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {servers.map((s) => (
          <Panel key={s.id}>
            <div className="mb-3 flex items-start justify-between gap-2">
              <div className="min-w-0">
                <h2 className="truncate font-semibold text-white">{s.name}</h2>
                <p className="muted break-all font-mono text-xs">{s.id}</p>
              </div>
              <ServerBadge server={s} />
            </div>
            {s.delivery === 'agent' ? (
              <>
                <dl className="grid grid-cols-2 gap-y-2 text-sm">
                  <dt className="text-zinc-400">Delivery</dt><dd className="text-zinc-100">Windows desktop agent</dd>
                  <dt className="text-zinc-400">Status</dt><dd className="text-zinc-100">Not monitored</dd>
                </dl>
                {s.commandTemplate && (
                  <div className="mt-3">
                    <p className="muted mb-1">Command template</p>
                    <code className="block break-all rounded-xl border border-line bg-[#1f1260]/45 p-2 font-mono text-xs text-accent-soft">{s.commandTemplate}</code>
                  </div>
                )}
              </>
            ) : (
              <>
                <dl className="grid grid-cols-2 gap-y-2 text-sm">
                  <dt className="text-zinc-400">Players</dt><dd className="text-zinc-100">{s.online ? `${s.playerCount} / ${s.maxPlayers}` : `- / ${s.maxPlayers}`}</dd>
                  <dt className="text-zinc-400">Last seen</dt><dd className="text-zinc-100" title={fmt(s.lastSeen)}>{timeAgo(s.lastSeen)}</dd>
                  <dt className="text-zinc-400">Connection</dt><dd className="capitalize text-zinc-100">{s.connectionState}</dd>
                </dl>
                {s.connectionDetail && <p className="muted mt-3">{s.connectionDetail}</p>}
              </>
            )}
            {admin && (
              <div className="mt-4 flex flex-wrap gap-2">
                {s.delivery !== 'agent' &&
                  (s.connectionState === 'connected' ? (
                    <button className="btn" disabled={busy === s.id} onClick={() => void run(s.id, () => api.post(`/api/servers/${s.id}/disconnect`))}><Unplug size={15} /> Disconnect</button>
                  ) : (
                    <button className="btn" disabled={busy === s.id} onClick={() => void run(s.id, () => api.post(`/api/servers/${s.id}/connect`))}><Plug size={15} /> Connect</button>
                  ))}
                <button className="btn" onClick={() => open(s)}><Pencil size={15} /> Edit</button>
                <button className="btn-danger" onClick={() => setRemoving(s)}><Trash2 size={15} /> Remove</button>
              </div>
            )}
          </Panel>
        ))}
      </div>

      <Modal open={editing !== null} onClose={() => setEditing(null)} title={editing === 'new' ? 'Add server' : 'Edit server'}>
        <form onSubmit={submit} className="space-y-3">
          {formErr && <ErrorBox message={formErr} />}
          <div>
            <label htmlFor="n" className="mb-1 block text-sm text-zinc-300">Server name</label>
            <input id="n" className="input" value={form.name} onChange={(e) => set('name', e.target.value)} required minLength={2} maxLength={64} />
          </div>
          <div>
            <label htmlFor="d" className="mb-1 block text-sm text-zinc-300">Delivery</label>
            <select id="d" className="input" value={form.delivery} onChange={(e) => set('delivery', e.target.value as Delivery)}>
              <option value="integration">Integration (not available yet)</option>
              <option value="agent">Windows desktop agent</option>
            </select>
          </div>
          {form.delivery === 'agent' && (
            <div>
              <label htmlFor="t" className="mb-1 block text-sm text-zinc-300">Command template</label>
              <input id="t" className="input font-mono" value={form.commandTemplate} onChange={(e) => set('commandTemplate', e.target.value)} required maxLength={300} placeholder="<command> {message}" />
              <p className="muted mt-1">The exact text the agent copies for you. Use {'{message}'} once and optionally {'{type}'}. Nexus Connect does not know Emergency Hamburg's command syntax, so enter what your server's command panel accepts.</p>
            </div>
          )}
          <div>
            <label htmlFor="r" className="mb-1 block text-sm text-zinc-300">Integration reference (optional)</label>
            <input id="r" className="input" value={form.ehRef} onChange={(e) => set('ehRef', e.target.value)} maxLength={128} />
          </div>
          <div>
            <label htmlFor="m" className="mb-1 block text-sm text-zinc-300">Maximum players</label>
            <input id="m" type="number" min={1} max={200} className="input" value={form.maxPlayers} onChange={(e) => set('maxPlayers', Number(e.target.value))} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
            <button className="btn-primary" disabled={busy === 'form'}>{editing === 'new' ? 'Add server' : 'Save changes'}</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(removing)} onClose={() => setRemoving(null)} title="Remove server">
        <div className="mb-4"><Notice tone="warn">Pending and draft broadcasts for {removing?.name} will be marked failed and active agent jobs stopped. History is kept.</Notice></div>
        <div className="flex justify-end gap-2">
          <button className="btn" onClick={() => setRemoving(null)}>Cancel</button>
          <button
            className="btn-danger"
            onClick={() => removing && void run(removing.id, async () => { await api.del(`/api/servers/${removing.id}`); setRemoving(null) })}
          >
            Remove server
          </button>
        </div>
      </Modal>
    </div>
  )
}
