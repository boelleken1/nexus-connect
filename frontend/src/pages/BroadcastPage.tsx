import { FormEvent, useEffect, useState } from 'react'
<<<<<<< HEAD
import { RepeatPanel } from '../components/Repeat'
import { Check, Loader2, Monitor, Play, Plus, Trash2, X } from '../lib/icons'
=======
import { Loader2, Monitor, Play, Plus, Trash2, X } from '../lib/icons'
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import type { Broadcast, Preset } from '../lib/types'
import { ACTIVE_STATUSES, Empty, ErrorBox, Notice, Panel, StatusBadge, fmt } from '../lib/ui'

interface CommandInfo {
  template: string
}

const MAX = 400

function preview(template: string, message: string) {
  return template.replace('{message}', message || '...')
}

<<<<<<< HEAD
function splitParts(command: string): string[] {
  const words = command.split(' ')
  if (words.length >= 4 && words[2].startsWith('@')) {
    return [`${words[0]} ${words[1]} `, `${words[2]} `, words.slice(3).join(' ')]
  }
  return [command]
}

function Parts({ template, message }: { template: string; message: string }) {
  const parts = splitParts(preview(template, message))
  return (
    <span className="inline-flex min-w-0 flex-wrap items-center gap-1.5" key={parts.join('|')} aria-label={`Pasted in ${parts.length} parts`}>
      {parts.map((part, i) => (
        <span key={i} className="part max-w-full !whitespace-pre-wrap break-all" style={{ ['--i' as string]: i }}>
          {part}
        </span>
      ))}
    </span>
  )
}

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
export default function BroadcastPage() {
  const { can } = useAuth()
  const { presets, broadcasts, agent, refresh } = useLive()
  const [template, setTemplate] = useState('message broadcast @all {message}')
  const [message, setMessage] = useState('')
  const [title, setTitle] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
<<<<<<< HEAD
  const broadcaster = can('user')
=======
  const broadcaster = can('broadcaster')
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  const active = broadcasts.find((b) => ACTIVE_STATUSES.includes(b.status))
  const recent = broadcasts.filter((b) => b.id !== active?.id).slice(0, 5)
  const ready = agent.connected && !active

  useEffect(() => {
    api.get<CommandInfo>('/api/command').then((c) => setTemplate(c.template)).catch(() => undefined)
  }, [])

  const act = async (key: string, fn: () => Promise<unknown>) => {
    setBusy(key)
    setError(null)
    try {
      await fn()
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(null)
    }
  }

  const run = (text: string, key: string) => act(key, () => api.post<Broadcast>('/api/broadcasts', { message: text }))

  const runNew = (e: FormEvent) => {
    e.preventDefault()
    void run(message.trim(), 'new').then(() => setMessage(''))
  }

  const save = () =>
    act('save', async () => {
      await api.post<Preset>('/api/presets', { title: title.trim(), message: message.trim() })
      setTitle('')
      await refresh()
    })

  const remove = (p: Preset) =>
    act(`del-${p.id}`, async () => {
      await api.del(`/api/presets/${p.id}`)
      await refresh()
    })

<<<<<<< HEAD
  const confirmSent = (b: Broadcast) => act(`confirm-${b.id}`, () => api.post(`/api/broadcasts/${b.id}/confirm`))
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  const cancel = (b: Broadcast) => act(`cancel-${b.id}`, () => api.post(`/api/broadcasts/${b.id}/cancel`))
  const again = (b: Broadcast) => act(`again-${b.id}`, () => api.post(`/api/broadcasts/${b.id}/run`))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <h1>Broadcast</h1>
          <p className="muted">Pick a broadcast and press Run. Your desktop agent does the rest.</p>
        </div>
        <span className={`pill-nav flex items-center gap-2 px-3 py-1.5 text-xs ${agent.connected ? 'text-signal' : 'text-fg'}`}>
          <Monitor size={15} className={agent.connected ? 'text-signal' : 'text-muted'} />
          {agent.connected ? 'Agent connected' : 'Agent offline'}
        </span>
      </div>

<<<<<<< HEAD
            {broadcaster && !agent.connected && (
=======
      {!broadcaster && <Notice tone="info">Your role can read broadcasts but not run them. Ask the owner for broadcaster access.</Notice>}
      {broadcaster && !agent.connected && (
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        <Notice tone="warn">
          Start the Nexus Connect desktop agent on the PC where you play and sign in with this account. Run unlocks as soon as it connects.
        </Notice>
      )}
      {error && <ErrorBox message={error} />}

      {active && (
        <Panel title="Running now">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <StatusBadge status={active.status} />
              <span className="muted text-xs">{fmt(active.createdAt)}</span>
            </div>
            <p className="min-w-0 break-words text-fg">{active.message}</p>
            <p className="muted break-words">{active.statusDetail}</p>
            <ol className="muted list-decimal space-y-1 pl-5 text-xs">
<<<<<<< HEAD
              <li>The command is copied and Roblox is brought to the front. If Roblox is not detected, it is only copied.</li>
              <li>Open the chat in Roblox. With auto-paste on, the agent pastes the command in the parts shown on the card; otherwise press Ctrl+V. Press Enter yourself.</li>
              <li>Press &quot;I ran it&quot; below so it is marked as sent. Nothing is marked sent before you confirm.</li>
            </ol>
            {broadcaster && active.status === 'prepared' && (
              <button className="btn-primary mr-2" disabled={busy !== null} onClick={() => void confirmSent(active)}>
                {busy === `confirm-${active.id}` ? <Loader2 size={15} className="animate-spin" /> : <Check size={15} />} I ran it
              </button>
            )}
=======
              <li>The agent counts down, then brings Roblox to the front and copies the command.</li>
              <li>Open the chat in Roblox, press Ctrl+V, then Enter.</li>
              <li>Confirm in the agent so it is marked as sent. Nothing is marked sent before you confirm.</li>
            </ol>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            {broadcaster && (
              <button className="btn" disabled={busy !== null} onClick={() => void cancel(active)}>
                {busy === `cancel-${active.id}` ? <Loader2 size={15} className="animate-spin" /> : <X size={15} />} Cancel
              </button>
            )}
          </div>
        </Panel>
      )}

      <Panel title="Your broadcasts">
        {presets.length === 0 ? (
          <Empty title="Nothing saved yet" hint="Write a message below and press Save to keep it here. Then you can run it with one click." />
        ) : (
          <ul className="grid gap-3 sm:grid-cols-2">
            {presets.map((p) => (
              <li key={p.id} className="flex min-w-0 flex-col justify-between gap-3 rounded-2xl border border-edge/20 bg-surface/5 p-4">
                <div className="min-w-0">
                  <p className="break-words font-medium text-fg">{p.title}</p>
                  <p className="mt-1 break-words text-sm text-muted">{p.message}</p>
<<<<<<< HEAD
                  <p className="mt-2"><Parts template={template} message={p.message} /></p>
=======
                  <p className="mt-2 break-all font-mono text-[11px] text-muted">{preview(template, p.message)}</p>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
                </div>
                {broadcaster && (
                  <div className="flex items-center justify-between gap-2">
                    <button className="btn-primary !px-4 !py-2" disabled={!ready || busy !== null} onClick={() => void run(p.message, p.id)}>
                      {busy === p.id ? <Loader2 size={15} className="animate-spin" /> : <Play size={15} />} Run
                    </button>
                    <button className="btn !px-2.5 !py-2" disabled={busy !== null} onClick={() => void remove(p)} aria-label={`Remove ${p.title}`} title="Remove">
                      <Trash2 size={15} />
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </Panel>

      {broadcaster && (
        <Panel title="Write a new broadcast">
          <form onSubmit={runNew} className="space-y-3">
            <div>
              <label htmlFor="msg" className="mb-1.5 block text-sm text-muted">Message</label>
              <textarea id="msg" className="input min-h-[88px] resize-y" maxLength={MAX} value={message} onChange={(e) => setMessage(e.target.value.replace(/[\r\n]+/g, ' '))} required />
              <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
<<<<<<< HEAD
                <span className="min-w-0"><Parts template={template} message={message.trim()} /></span>
=======
                <span className="min-w-0 break-all font-mono">{preview(template, message.trim())}</span>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
                <span>{message.length}/{MAX}</span>
              </div>
            </div>
            <div className="flex flex-wrap items-end gap-3">
              <button className="btn-primary" disabled={!ready || busy !== null || !message.trim()}>
                {busy === 'new' ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />} Run now
              </button>
              <div className="flex min-w-0 flex-1 flex-wrap items-end gap-2 sm:justify-end">
                <div className="min-w-0 flex-1 sm:max-w-[14rem]">
                  <label htmlFor="ttl" className="mb-1 block text-xs text-muted">Name (to save it)</label>
                  <input id="ttl" className="input !py-2" maxLength={60} value={title} onChange={(e) => setTitle(e.target.value)} />
                </div>
                <button type="button" className="btn" disabled={busy !== null || !message.trim() || !title.trim()} onClick={() => void save()}>
                  <Plus size={15} /> Save
                </button>
              </div>
            </div>
          </form>
        </Panel>
      )}

<<<<<<< HEAD
      {broadcaster && <RepeatPanel message={message} ready={ready} />}

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      <Panel title="Recent">
        {recent.length === 0 ? (
          <Empty title="No broadcasts yet" />
        ) : (
          <ul className="divide-y divide-line">
            {recent.map((b) => (
              <li key={b.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="break-words text-sm text-fg">{b.message}</p>
                  <p className="muted break-words text-xs">{b.senderName}, {fmt(b.createdAt)}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <StatusBadge status={b.status} />
                  {broadcaster && ['failed', 'cancelled'].includes(b.status) && (
                    <button className="btn !px-3 !py-1" disabled={!ready || busy !== null} onClick={() => void again(b)}>Run again</button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  )
}
