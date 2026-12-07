import { useCallback, useEffect, useState } from 'react'
import { Activity, Database, Monitor, Radio, Wifi } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useLive } from '../lib/live'
import { ErrorBox, Notice, Panel, Spinner, fmt } from '../lib/ui'

interface DevStatus {
  app: { name: string; version: string; build: string; environment: string }
  fastapi: { status: string; uptimeSeconds: number }
  mongodb: { status: string; latencyMs: number | null }
  websocket: { status: string; clients: number }
  agents: { connected: number }
  eh: { status: string; mode: string; detail: string; mockAvailable: boolean }
}

interface LogItem {
  ts: string
  level: string
  source: string
  message: string
}

const CATEGORIES = [
  ['api', 'API'],
  ['error', 'Errors'],
  ['connection', 'Connections'],
  ['reconnect', 'Reconnects'],
  ['broadcast', 'Broadcasts'],
] as const

const LEVEL_TONE: Record<string, string> = {
  error: 'text-red-300',
  critical: 'text-red-300',
  warn: 'text-candle',
  warning: 'text-candle',
  info: 'text-zinc-300',
}

function uptime(s: number) {
  const d = Math.floor(s / 86400)
  const h = Math.floor((s % 86400) / 3600)
  const m = Math.floor((s % 3600) / 60)
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m ${s % 60}s`
}

function Stat({ icon: Icon, label, value, ok }: { icon: typeof Activity; label: string; value: string; ok: boolean }) {
  return (
    <div className="glass p-4">
      <div className="mb-2 flex items-center gap-2 text-sm text-zinc-400"><Icon size={15} /> {label}</div>
      <p className={`text-lg font-semibold ${ok ? 'text-signal' : 'text-candle'}`}>{value}</p>
    </div>
  )
}

export default function Developer() {
  const { servers, devPing, wsState } = useLive()
  const [status, setStatus] = useState<DevStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [category, setCategory] = useState<(typeof CATEGORIES)[number][0]>('api')
  const [logs, setLogs] = useState<LogItem[]>([])
  const [logsLoading, setLogsLoading] = useState(true)
  const [serverId, setServerId] = useState('')
  const [testMessage, setTestMessage] = useState('Nexus Connect test broadcast')
  const [playerCount, setPlayerCount] = useState(10)
  const [confirmText, setConfirmText] = useState('')
  const [feedback, setFeedback] = useState<string | null>(null)
  const [integration, setIntegration] = useState<unknown>(null)

  const loadStatus = useCallback(async () => {
    try {
      setStatus(await api.get<DevStatus>('/api/developer/status'))
      setError(null)
    } catch (e) {
      setError(errText(e))
    }
  }, [])

  const loadLogs = useCallback(async () => {
    setLogsLoading(true)
    try {
      const r = await api.get<{ items: LogItem[] }>(`/api/developer/logs?category=${category}&limit=150`)
      setLogs(r.items)
    } catch (e) {
      setError(errText(e))
    } finally {
      setLogsLoading(false)
    }
  }, [category])

  useEffect(() => {
    void loadStatus()
    const t = window.setInterval(loadStatus, 10000)
    return () => window.clearInterval(t)
  }, [loadStatus])

  useEffect(() => {
    void loadLogs()
  }, [loadLogs])

  useEffect(() => {
    if (!serverId && servers.length) setServerId(servers[0].id)
  }, [servers, serverId])

  const act = async (label: string, fn: () => Promise<unknown>) => {
    setError(null)
    setFeedback(null)
    try {
      await fn()
      setFeedback(label)
      await loadStatus()
    } catch (e) {
      setError(errText(e))
    }
  }

  const mock = status?.eh.mode === 'mock'

  return (
    <div className="space-y-6">
      <div>
        <h1>Developer</h1>
        <p className="muted">System diagnostics, logs and testing tools. No secrets are shown here.</p>
      </div>

      {error && <ErrorBox message={error} />}
      {feedback && <Notice tone="info">{feedback}</Notice>}
      {!status && !error && <Spinner />}

      {status && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <Stat icon={Activity} label="FastAPI" value={`${status.fastapi.status === 'ok' ? 'Running' : 'Error'}, up ${uptime(status.fastapi.uptimeSeconds)}`} ok={status.fastapi.status === 'ok'} />
            <Stat icon={Database} label="MongoDB" value={status.mongodb.status === 'ok' ? `${status.mongodb.latencyMs} ms` : 'Unreachable'} ok={status.mongodb.status === 'ok'} />
            <Stat icon={Wifi} label="WebSocket" value={`${status.websocket.clients} client${status.websocket.clients === 1 ? '' : 's'}`} ok={status.websocket.status === 'ok'} />
            <Stat icon={Monitor} label="Desktop agents" value={`${status.agents.connected} connected`} ok={status.agents.connected > 0} />
            <Stat icon={Radio} label="EH integration" value={mock ? 'Mock (simulated)' : status.eh.status === 'ok' ? 'Real' : 'Unavailable'} ok={!mock && status.eh.status === 'ok'} />
          </div>

          <Panel title="System">
            <dl className="grid gap-y-2 text-sm sm:grid-cols-2">
              <div className="flex justify-between gap-4 sm:pr-8"><dt className="text-zinc-400">App</dt><dd className="text-zinc-100">{status.app.name}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-400">Version</dt><dd className="text-zinc-100">{status.app.version}</dd></div>
              <div className="flex justify-between gap-4 sm:pr-8"><dt className="text-zinc-400">Build</dt><dd className="text-zinc-100">{status.app.build}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-400">Environment</dt><dd className="text-zinc-100">{status.app.environment}</dd></div>
            </dl>
            <p className="muted mt-4">{status.eh.detail}</p>
          </Panel>
        </>
      )}

      <Panel
        title="Logs"
        action={<button className="btn !px-3 !py-1" onClick={() => void loadLogs()}>Refresh</button>}
      >
        <div className="mb-3 flex flex-wrap gap-2" role="tablist">
          {CATEGORIES.map(([key, label]) => (
            <button
              key={key}
              role="tab"
              aria-selected={category === key}
              onClick={() => setCategory(key)}
              className={`rounded-xl border px-3 py-1.5 text-sm ${category === key ? 'border-accent bg-accent/20 text-white' : 'border-line text-zinc-400 hover:text-white'}`}
            >
              {label}
            </button>
          ))}
        </div>
        {logsLoading ? (
          <Spinner />
        ) : logs.length === 0 ? (
          <p className="muted py-6 text-center">No entries in this category.</p>
        ) : (
          <div className="max-h-96 overflow-auto rounded-xl border border-line bg-[#1f1260]/45 p-3 font-mono text-xs">
            {logs.map((l, i) => (
              <div key={i} className="flex gap-3 py-0.5">
                <span className="shrink-0 text-zinc-500">{fmt(l.ts)}</span>
                <span className={`shrink-0 uppercase ${LEVEL_TONE[l.level] ?? 'text-zinc-300'}`}>{l.level}</span>
                <span className="break-all text-zinc-200">{l.message}</span>
              </div>
            ))}
          </div>
        )}
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Testing">
          <div className="space-y-5">
            <div>
              <p className="mb-2 text-sm text-zinc-200">Mock EH server</p>
              <p className="muted mb-2">Simulates Emergency Hamburg. Nothing is sent to the real game.</p>
              <button
                className="btn"
                disabled={!status?.eh.mockAvailable}
                onClick={() => void act(mock ? 'Mock integration disabled' : 'Mock integration enabled', () => api.post('/api/developer/mock', { enabled: !mock }))}
              >
                {mock ? 'Disable mock integration' : 'Enable mock integration'}
              </button>
              {status && !status.eh.mockAvailable && <p className="muted mt-2">Mock is disabled in production.</p>}
            </div>

            <div>
              <label htmlFor="ds" className="mb-1 block text-sm text-zinc-300">Server</label>
              <select id="ds" className="input" value={serverId} onChange={(e) => setServerId(e.target.value)}>
                {servers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>

            {mock && serverId && (
              <div className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <button className="btn" onClick={() => void act('Server set online', () => api.post(`/api/developer/mock/servers/${serverId}/state`, { online: true }))}>Simulate online</button>
                  <button className="btn" onClick={() => void act('Server set offline', () => api.post(`/api/developer/mock/servers/${serverId}/state`, { online: false }))}>Simulate offline</button>
                </div>
                <div className="flex items-end gap-2">
                  <div className="flex-1">
                    <label htmlFor="pc" className="mb-1 block text-sm text-zinc-300">Player count</label>
                    <input id="pc" type="number" min={0} max={200} className="input" value={playerCount} onChange={(e) => setPlayerCount(Number(e.target.value))} />
                  </div>
                  <button className="btn" onClick={() => void act('Player count updated', () => api.post(`/api/developer/mock/servers/${serverId}/state`, { playerCount }))}>Apply</button>
                </div>
              </div>
            )}

            <div>
              <label htmlFor="tm" className="mb-1 block text-sm text-zinc-300">Test broadcast</label>
              <input id="tm" className="input mb-2" maxLength={200} value={testMessage} onChange={(e) => setTestMessage(e.target.value)} />
              <button className="btn" disabled={!serverId || !testMessage.trim()} onClick={() => void act('Test broadcast created. Check History for its real status.', () => api.post('/api/developer/test-broadcast', { serverId, message: testMessage }))}>
                Send test broadcast
              </button>
            </div>

            <div>
              <p className="mb-2 text-sm text-zinc-200">WebSocket</p>
              <button className="btn" disabled={wsState !== 'open'} onClick={() => void act('Ping sent through the server', () => api.post('/api/developer/ws-test'))}>Test WebSocket</button>
              {devPing && <p className="muted mt-2">Last test received {fmt(devPing)}</p>}
            </div>
          </div>
        </Panel>

        <Panel title="Tools">
          <div className="space-y-5">
            <div className="flex flex-wrap gap-2">
              <button className="btn" onClick={() => void act('Rate-limit counters cleared', () => api.post('/api/developer/tools/clear-cache'))}>Clear cache</button>
              <button className="btn" onClick={() => void act('Configuration reloaded', () => api.post('/api/developer/tools/reload-config'))}>Reload configuration</button>
              <button className="btn" onClick={() => void act('Integration checked', async () => setIntegration(await api.post('/api/developer/tools/check-integration')))}>Check integration status</button>
            </div>
            {integration !== null && (
              <pre className="max-h-48 overflow-auto rounded-xl border border-line bg-[#1f1260]/45 p-3 text-xs text-zinc-300">{JSON.stringify(integration, null, 2)}</pre>
            )}
            <div className="border-t border-line pt-4">
              <p className="mb-1 text-sm text-zinc-200">Reset development data</p>
              <p className="muted mb-2">Deletes all broadcasts and connection events. Servers and users are kept. Disabled in production.</p>
              <div className="flex gap-2">
                <input className="input" aria-label="Type RESET to confirm" placeholder="Type RESET" value={confirmText} onChange={(e) => setConfirmText(e.target.value)} maxLength={16} />
                <button
                  className="btn-danger"
                  disabled={confirmText !== 'RESET'}
                  onClick={() => void act('Development data reset', async () => { await api.post('/api/developer/tools/reset-dev-data', { confirm: confirmText }); setConfirmText('') })}
                >
                  Reset
                </button>
              </div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  )
}
