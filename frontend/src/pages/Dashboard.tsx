import { useEffect, useState, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { Activity, AlertTriangle, ArrowRight, Radio, Send, Server } from '../lib/icons'
import { Mark } from '../components/Effects'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { Empty, ErrorBox, Panel, ServerBadge, Spinner, StatusBadge, TypeBadge, deliveryNote, timeAgo } from '../lib/ui'

interface Health {
  api: { status: string; version?: string }
  db: { status: string; latencyMs: number | null }
  eh: { status: string; mode: string; detail: string }
}

export default function Dashboard() {
  const { can } = useAuth()
  const { servers, broadcasts, loading, error, wsState, agent } = useLive()
  const [health, setHealth] = useState<Health | null>(null)

  useEffect(() => {
    let alive = true
    const load = async () => {
      try {
        const [api, db, eh] = await Promise.all(['/health', '/health/database', '/health/eh'].map((u) => fetch(u).then((r) => r.json())))
        if (alive) setHealth({ api, db, eh })
      } catch {
        if (alive) setHealth(null)
      }
    }
    void load()
    const t = window.setInterval(load, 15000)
    return () => {
      alive = false
      window.clearInterval(t)
    }
  }, [])

  const integration = servers.filter((s) => s.delivery !== 'agent')
  const agentServers = servers.filter((s) => s.delivery === 'agent')
  const online = integration.filter((s) => s.online)
  const players = online.reduce((n, s) => n + s.playerCount, 0)
  const inProgress = broadcasts.filter((b) => b.status === 'pending' || b.status === 'countdown' || b.status === 'prepared')
  const failed = broadcasts.filter((b) => b.status === 'failed')

  const stats = [
    { icon: Server, label: integration.length ? 'Servers online' : 'Agent servers', value: integration.length ? `${online.length} of ${integration.length}` : String(agentServers.length) },
    { icon: Activity, label: 'Players connected', value: integration.length ? String(players) : 'Not monitored' },
    { icon: Send, label: 'Broadcasts in progress', value: String(inProgress.length) },
    { icon: AlertTriangle, label: 'Failed broadcasts', value: String(failed.length) },
  ]

  const sys: [string, string, boolean][] = [
    ['API', health ? `v${health.api.version ?? '?'}` : 'Unreachable', health?.api.status === 'ok'],
    ['MongoDB', health ? (health.db.latencyMs != null ? `${health.db.latencyMs} ms` : 'Error') : 'Unknown', health?.db.status === 'ok'],
    ['WebSocket', wsState === 'open' ? 'Connected' : wsState === 'connecting' ? 'Connecting' : 'Disconnected', wsState === 'open'],
    ['EH integration', health ? (health.eh.mode === 'mock' ? 'Mock (simulated)' : health.eh.status === 'ok' ? 'Real' : 'Unavailable') : 'Unknown', health?.eh.status === 'ok' && health.eh.mode === 'real'],
  ]
  if (agentServers.length && can('broadcaster')) {
    sys.push(['Desktop agent', agent.connected ? 'Connected' : 'Not connected', agent.connected])
  }

  return (
    <div className="space-y-10">
      {error && <ErrorBox message={error} />}
      {loading && <Spinner />}

      <section className="grid items-center gap-8 lg:grid-cols-[1.15fr_0.9fr_20rem]">
        <div className="rise" style={{ '--i': 0 } as CSSProperties}>
          <p className="mb-4 text-xs tracking-[0.3em] text-zinc-300">EMERGENCY HAMBURG</p>
          <h1 className="!text-5xl !leading-[1.05] md:!text-6xl">
            Broadcasts for
            <br />
            your private
            <br />
            servers
          </h1>
          <p className="mt-5 max-w-md text-base leading-relaxed text-zinc-300">
            Write a message once, pick the server, and Nexus Connect hands it to your desktop agent. Nothing counts as sent until you confirm it.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-3">
            {can('broadcaster') && (
              <Link to="/broadcast" className="btn-primary !px-6 !py-3">
                <Radio size={16} /> New broadcast
              </Link>
            )}
            <Link to="/history" className="btn !px-5 !py-3">
              View history <ArrowRight size={15} />
            </Link>
          </div>
        </div>

        <div className="relative hidden h-72 items-center justify-center lg:flex rise" style={{ '--i': 1 } as CSSProperties} aria-hidden="true">
          <span className="absolute h-56 w-56 animate-ring rounded-full border border-white/30" />
          <span className="absolute h-56 w-56 animate-ring rounded-full border border-white/20" style={{ animationDelay: '1.6s' }} />
          <div className="relative flex h-44 w-44 items-center justify-center rounded-full border border-white/35 bg-white/15 shadow-[0_0_80px_rgba(255,190,100,0.5)] backdrop-blur-md">
            <Mark size={88} />
          </div>
        </div>

        <aside className="glass rise p-5" style={{ '--i': 2 } as CSSProperties}>
          <p className="mb-1 text-xs tracking-[0.25em] text-zinc-300">SYSTEM</p>
          <h2 className="mb-4 text-2xl font-light text-white">Status</h2>
          <ul className="space-y-3">
            {sys.map(([name, value, ok]) => (
              <li key={name} className="flex items-center justify-between gap-3 text-sm">
                <span className="text-zinc-300">{name}</span>
                <span className={`flex items-center gap-2 ${ok ? 'text-signal' : 'text-candle'}`}>
                  <span className={`h-1.5 w-1.5 rounded-full ${ok ? 'bg-signal' : 'bg-candle'}`} />
                  {value}
                </span>
              </li>
            ))}
          </ul>
          {health?.eh.mode === 'real' && health.eh.status !== 'ok' && <p className="muted mt-4">{health.eh.detail}</p>}
        </aside>
      </section>

      <dl className="grid grid-cols-2 gap-y-6 border-t border-white/20 pt-6 lg:grid-cols-4">
        {stats.map((s, i) => (
          <div key={s.label} className={`rise flex items-start gap-3 px-1 lg:px-5 ${i > 0 ? 'lg:border-l lg:border-white/20' : 'lg:pl-0'}`} style={{ '--i': i + 3 } as CSSProperties}>
            <s.icon size={20} className="mt-1 shrink-0 text-zinc-300" />
            <div>
              <dd className="text-2xl font-light text-white">{s.value}</dd>
              <dt className="text-sm text-zinc-400">{s.label}</dt>
            </div>
          </div>
        ))}
      </dl>

      <Panel title="Servers">
        {servers.length === 0 ? (
          <Empty title="No servers yet" hint="Add an Emergency Hamburg private server on the Servers page." />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            {servers.map((s) => (
              <Link to={`/broadcast?server=${s.id}`} key={s.id} className="rounded-xl border border-line bg-[#1f1260]/45 p-4 transition-all duration-200 hover:-translate-y-0.5 hover:border-white/40 hover:bg-white/10">
                <div className="mb-3 flex items-start justify-between gap-2">
                  <p className="font-medium text-white">{s.name}</p>
                  <ServerBadge server={s} />
                </div>
                {s.delivery === 'agent' ? (
                  <p className="muted">Broadcasts are prepared by your Windows desktop agent. Server status is not monitored.</p>
                ) : s.online ? (
                  <>
                    <div className="h-1.5 overflow-hidden rounded-full bg-zinc-700">
                      <div className="h-full bg-signal" style={{ width: `${Math.min(100, (s.playerCount / s.maxPlayers) * 100)}%` }} />
                    </div>
                    <p className="muted mt-2">{s.playerCount} / {s.maxPlayers} players</p>
                  </>
                ) : (
                  <p className="muted">Last seen {timeAgo(s.lastSeen)}</p>
                )}
              </Link>
            ))}
          </div>
        )}
      </Panel>

      <Panel title="Recent broadcasts" action={<Link to="/history" className="text-sm text-accent-soft hover:underline">View all</Link>}>
        {broadcasts.length === 0 ? (
          <Empty title="No broadcasts yet" hint="Broadcasts you send will appear here in real time." />
        ) : (
          <ul className="divide-y divide-line">
            {broadcasts.slice(0, 6).map((b) => (
              <li key={b.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div className="min-w-0">
                  <p className="truncate text-sm text-zinc-100">{b.message}</p>
                  <p className="muted">{b.serverName} by {b.senderName}, {timeAgo(b.createdAt)}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {deliveryNote(b) && <span className="text-xs text-zinc-500">{deliveryNote(b)}</span>}
                  <TypeBadge type={b.type} />
                  <StatusBadge status={b.status} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  )
}
