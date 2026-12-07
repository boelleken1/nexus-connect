import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Loader2, Send, XCircle } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import type { Broadcast, BroadcastType } from '../lib/types'
import { Empty, ErrorBox, Modal, Notice, Panel, ServerBadge, StatusBadge, TYPES, TYPE_LABEL, TypeBadge } from '../lib/ui'

const MAX = 500
const CANCELLABLE = ['pending', 'countdown', 'prepared']

function resultText(b: Broadcast): string {
  switch (b.status) {
    case 'sent':
      if (b.deliveryMode === 'mock') return 'Delivery confirmed by the mock integration. This was a simulation; nothing reached Emergency Hamburg.'
      if (b.deliveryMode === 'agent-operator') return 'You confirmed the command was run in game. Emergency Hamburg did not verify this, so it is recorded as operator-confirmed.'
      return 'Delivery confirmed by the integration.'
    case 'countdown':
      return 'Countdown running on your PC. Cancel here or in the agent window before it ends.'
    case 'prepared':
      return b.statusDetail ?? 'Command ready. It has not been run.'
    default:
      return b.statusDetail ?? ''
  }
}

export default function BroadcastPage() {
  const { can } = useAuth()
  const { servers, broadcasts, agent } = useLive()
  const [params] = useSearchParams()
  const [serverId, setServerId] = useState(params.get('server') ?? '')
  const [type, setType] = useState<BroadcastType>('announcement')
  const [message, setMessage] = useState('')
  const [schedule, setSchedule] = useState('')
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [resultId, setResultId] = useState<string | null>(null)
  const [posted, setPosted] = useState<Broadcast | null>(null)

  useEffect(() => {
    if (!serverId && servers.length) setServerId(servers[0].id)
  }, [servers, serverId])

  const server = servers.find((s) => s.id === serverId)
  const isAgent = server?.delivery === 'agent'
  const scheduled = schedule ? new Date(schedule) : null
  const isFuture = Boolean(scheduled && scheduled.getTime() > Date.now())
  const multiline = isAgent && /[\r\n]/.test(message)
  const result = (resultId && broadcasts.find((b) => b.id === resultId)) || posted

  if (!can('broadcaster')) {
    return <Notice tone="warn">Your role can view servers but cannot send broadcasts. Ask an admin for the broadcaster role.</Notice>
  }
  if (servers.length === 0) {
    return <Empty title="No servers available" hint="You have no accessible servers. An admin can add one or grant you access." />
  }

  const commandPreview =
    isAgent && server?.commandTemplate && message.trim() && !multiline
      ? server.commandTemplate.replace('{message}', () => message.trim()).replace('{type}', type)
      : null

  const submit = async (mode: 'send' | 'draft') => {
    if (!server) return
    setBusy(true)
    setError(null)
    try {
      const b = await api.post<Broadcast>('/api/broadcasts', {
        serverId: server.id,
        type,
        message,
        scheduledFor: scheduled ? scheduled.toISOString() : null,
        mode,
      })
      setPosted(b)
      setResultId(b.id)
      if (b.status !== 'failed') setMessage('')
      setConfirming(false)
    } catch (e) {
      setError(errText(e))
      setConfirming(false)
    } finally {
      setBusy(false)
    }
  }

  const cancel = async (id: string) => {
    setBusy(true)
    setError(null)
    try {
      setPosted(await api.post<Broadcast>(`/api/broadcasts/${id}/cancel`))
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(false)
    }
  }

  const agentBlocked = isAgent && !agent.connected && !isFuture
  const willQueue = isAgent ? isFuture : !server?.online || isFuture
  const sendLabel = isFuture ? 'Schedule broadcast' : isAgent ? 'Send to desktop agent' : server?.online ? 'Send broadcast' : 'Queue as pending'

  return (
    <div className="space-y-6">
      <div>
        <h1>Broadcast</h1>
        <p className="muted">Messages go only to the server you select.</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <Panel title="Compose" className="space-y-4 lg:col-span-3">
          <div>
            <label htmlFor="srv" className="mb-1 block text-sm text-zinc-300">Target server</label>
            <select id="srv" className="input" value={serverId} onChange={(e) => setServerId(e.target.value)}>
              {servers.map((s) => (
                <option key={s.id} value={s.id}>{s.name} {s.delivery === 'agent' ? '(desktop agent)' : s.online ? '' : '(offline)'}</option>
              ))}
            </select>
          </div>

          <fieldset>
            <legend className="mb-1 text-sm text-zinc-300">Type</legend>
            <div className="flex flex-wrap gap-2">
              {TYPES.map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setType(t)}
                  aria-pressed={type === t}
                  className={`rounded-xl border px-3 py-1.5 text-sm transition ${type === t ? 'border-accent bg-accent/20 text-white' : 'border-line text-zinc-400 hover:text-white'}`}
                >
                  {TYPE_LABEL[t]}
                </button>
              ))}
            </div>
          </fieldset>

          <div>
            <label htmlFor="msg" className="mb-1 block text-sm text-zinc-300">Message</label>
            <textarea id="msg" className="input min-h-32 resize-y" maxLength={MAX} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Server maintenance will begin shortly." />
            <p className="muted mt-1 text-right">{message.length} / {MAX}</p>
          </div>

          <div>
            <label htmlFor="when" className="mb-1 block text-sm text-zinc-300">Schedule (optional)</label>
            <input id="when" type="datetime-local" className="input" value={schedule} onChange={(e) => setSchedule(e.target.value)} />
          </div>

          {isAgent && (
            <Notice tone={agent.connected ? 'info' : 'warn'}>
              {agent.connected
                ? 'Your desktop agent will show a 10 second countdown you can cancel. It then copies the command and focuses the game. You run it in game and confirm in the agent.'
                : 'Your desktop agent is not connected. Start Nexus Connect Agent on your Windows PC and sign in to send. You can still save drafts.'}
            </Notice>
          )}
          {multiline && <ErrorBox message="Messages for desktop agent delivery must be a single line." />}
          {!isAgent && server && !server.online && !isFuture && (
            <Notice tone="warn">This server is offline. The broadcast will be stored as pending and is not delivered until the server reconnects.</Notice>
          )}
          {error && <ErrorBox message={error} />}

          <div className="flex flex-wrap justify-end gap-2">
            <button className="btn" disabled={busy || !message.trim() || multiline} onClick={() => void submit('draft')}>Save draft</button>
            <button className="btn-primary" disabled={busy || !message.trim() || !server || multiline || agentBlocked} onClick={() => setConfirming(true)}>
              <Send size={15} /> {sendLabel}
            </button>
          </div>
        </Panel>

        <div className="space-y-6 lg:col-span-2">
          <Panel title="Preview">
            {server && (
              <dl className="space-y-3 text-sm">
                <div className="flex items-center justify-between"><dt className="text-zinc-400">Server</dt><dd className="text-white">{server.name}</dd></div>
                <div className="flex items-center justify-between"><dt className="text-zinc-400">Status</dt><dd><ServerBadge server={server} /></dd></div>
                {!isAgent && <div className="flex items-center justify-between"><dt className="text-zinc-400">Players</dt><dd className="text-white">{server.online ? `${server.playerCount} / ${server.maxPlayers}` : '-'}</dd></div>}
                <div className="flex items-center justify-between"><dt className="text-zinc-400">Type</dt><dd><TypeBadge type={type} /></dd></div>
              </dl>
            )}
            <div className="mt-4 whitespace-pre-wrap break-words rounded-xl border border-line bg-[#1f1260]/45 p-3 text-sm text-zinc-100">
              {message || <span className="text-zinc-600">Your message appears here.</span>}
            </div>
            {commandPreview && (
              <div className="mt-3">
                <p className="muted mb-1">Command the agent will copy</p>
                <code className="block break-all rounded-xl border border-line bg-[#1f1260]/45 p-3 font-mono text-xs text-accent-soft">{commandPreview}</code>
              </div>
            )}
          </Panel>

          {result && (
            <Panel title="Result">
              <div className="mb-2 flex flex-wrap items-center gap-2"><StatusBadge status={result.status} /><span className="muted">{result.serverName}</span></div>
              <p className="text-sm text-zinc-200">{resultText(result)}</p>
              {CANCELLABLE.includes(result.status) && result.delivery === 'agent' && (
                <button className="btn-danger mt-3" disabled={busy} onClick={() => void cancel(result.id)}>
                  <XCircle size={15} /> Cancel broadcast
                </button>
              )}
            </Panel>
          )}
        </div>
      </div>

      <Modal open={confirming} onClose={() => setConfirming(false)} title="Confirm broadcast">
        <p className="mb-3 text-sm text-zinc-300">
          {willQueue ? 'This will be stored for' : isAgent ? 'Your desktop agent will prepare this for' : 'This will be sent to'} <strong className="text-white">{server?.name}</strong> only.
        </p>
        {isAgent && !isFuture && (
          <div className="mb-3">
            <Notice tone="info">A countdown appears on your PC and you can cancel it. The command is copied to your clipboard and is not run until you run it in game.</Notice>
          </div>
        )}
        {willQueue && (
          <div className="mb-3">
            <Notice tone="warn">{isFuture ? 'It is scheduled and will not be sent until the chosen time. Your desktop agent must be connected then.' : 'The server is offline. Nothing is delivered until it reconnects.'}</Notice>
          </div>
        )}
        <div className="mb-4 whitespace-pre-wrap break-words rounded-xl border border-line bg-[#1f1260]/45 p-3 text-sm">{message}</div>
        <div className="flex justify-end gap-2">
          <button className="btn" onClick={() => setConfirming(false)}>Cancel</button>
          <button className="btn-primary" disabled={busy} onClick={() => void submit('send')}>
            {busy && <Loader2 size={15} className="animate-spin" />} {sendLabel}
          </button>
        </div>
      </Modal>
    </div>
  )
}
