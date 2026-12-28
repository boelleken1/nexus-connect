import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { ArrowRight } from '../lib/icons'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { StatusBadge, timeAgo, useCountUp } from '../lib/ui'
import { useEggs } from '../eggs/store'

function ClassicHome() {
  const { user } = useAuth()
  const { broadcasts, agent, wsState } = useLive()
  const name = user?.displayName || user?.username || 'there'
  return (
    <div className="space-y-5">
      <div>
        <h1>Dashboard</h1>
        <p className="muted">Welcome back, {name}.</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="glass p-4"><p className="muted text-xs">Realtime</p><p className="mt-1 text-lg font-medium text-fg">{wsState === 'open' ? 'Connected' : 'Reconnecting'}</p></div>
        <div className="glass p-4"><p className="muted text-xs">Desktop agent</p><p className="mt-1 text-lg font-medium text-fg">{agent.connected ? 'Connected' : 'Offline'}</p></div>
        <div className="glass p-4"><p className="muted text-xs">Broadcasts loaded</p><p className="mt-1 text-lg font-medium text-fg">{broadcasts.length}</p></div>
      </div>
      <div className="flex flex-wrap gap-3">
        <Link to="/broadcast" className="btn-primary">New broadcast</Link>
        <Link to="/history" className="btn">History</Link>
        <Link to="/settings" className="btn">Settings</Link>
      </div>
      <div className="glass p-4">
        <h2 className="mb-3 text-base">Latest broadcasts</h2>
        {broadcasts.length === 0 ? (
          <p className="muted">Nothing sent yet.</p>
        ) : (
          <ul className="divide-y divide-line">
            {broadcasts.slice(0, 6).map((b) => (
              <li key={b.id} className="flex items-center justify-between gap-3 py-2">
                <span className="min-w-0 break-words text-sm text-fg">{b.message}</span>
                <span className="flex shrink-0 items-center gap-2"><span className="muted text-xs">{timeAgo(b.createdAt)}</span><StatusBadge status={b.status} /></span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}

export default function Home() {
  const { skin } = useEggs()
  return skin === 'nostalgia' ? <ClassicHome /> : <ModernHome />
}

function ModernHome() {
  const { user } = useAuth()
  const { broadcasts, agent, wsState } = useLive()
  const [today, setToday] = useState(0)
  const newest = broadcasts[0]?.id
  useEffect(() => {
    const start = new Date()
    start.setHours(0, 0, 0, 0)
    let alive = true
    api.get<{ count: number }>(`/api/broadcasts/stats?since=${encodeURIComponent(start.toISOString())}`)
      .then((r) => alive && setToday(r.count))
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [newest, broadcasts.length])
  const todayShown = useCountUp(today)
  const name = user?.displayName || user?.username || 'there'
  const last = broadcasts[0]
  const providers = user?.providers ?? []
  const needsGoogle = providers.length > 0 && !providers.includes('google')

  const big = 'glass group relative block min-h-[15rem] overflow-hidden p-0 transition-transform duration-300 hover:-translate-y-1'
  const shade = 'media-shade absolute inset-0'

  return (
    <div className="space-y-6">
      <div>
        <h1 className="!text-3xl sm:!text-4xl">What&apos;s the plan for today, {name}?</h1>
        <p className="muted mt-2 max-w-xl">Send a broadcast to your Emergency Hamburg private server, look back at what you sent, or tune the app.</p>
      </div>

      {needsGoogle && (
        <div className="glass flex flex-wrap items-center justify-between gap-3 p-4 text-sm text-fg">
          <span>You signed in with Discord. Connect Google too, so you can use either one.</span>
          <Link to="/settings" className="btn">Connect Google <ArrowRight size={14} /></Link>
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        <div className="glass slide-in flex items-center gap-3 p-4" style={{ ['--i' as string]: 0 }}>
          <span className={`pulse-dot h-2.5 w-2.5 rounded-full ${agent.connected ? 'bg-signal' : 'bg-faint'}`} />
          <div><p className="muted text-xs">Desktop agent</p><p className="text-sm font-medium text-fg">{agent.connected ? 'Connected' : 'Offline'}</p></div>
        </div>
        <div className="glass slide-in flex items-center gap-3 p-4" style={{ ['--i' as string]: 1 }}>
          <span className={`pulse-dot h-2.5 w-2.5 rounded-full ${wsState === 'open' ? 'bg-signal' : 'bg-candle'}`} />
          <div><p className="muted text-xs">Realtime</p><p className="text-sm font-medium text-fg">{wsState === 'open' ? 'Live' : 'Reconnecting'}</p></div>
        </div>
        <div className="glass slide-in flex items-center gap-3 p-4" style={{ ['--i' as string]: 2 }}>
          <span className="text-2xl font-light text-fg">{todayShown}</span>
          <div><p className="muted text-xs">Broadcasts today</p><p className="text-sm font-medium text-fg">{today === 1 ? '1 sent' : `${today} sent`}</p></div>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <Link to="/broadcast" className={big}>
          <video className="media-art absolute inset-0 h-full w-full object-cover" src="/media/broadcast.mp4" autoPlay muted loop playsInline aria-hidden="true" />
          <div className={shade} />
          <div className="relative flex h-full min-h-[15rem] flex-col justify-end gap-1 p-6 text-white">
            <h2 className="text-2xl font-normal !text-white">Broadcast</h2>
            <p className="text-sm text-white/80">Pick a message, press Run, and your agent pastes it in the game.</p>
          </div>
        </Link>

        <Link to="/history" className={big}>
          <img className="media-art absolute inset-0 h-full w-full object-cover" src="/media/history.gif" alt="" />
          <div className={shade} />
          <div className="relative flex h-full min-h-[15rem] flex-col justify-end gap-1 p-6 text-white">
            <h2 className="text-2xl font-normal !text-white">History</h2>
            <p className="text-sm text-white/80">Everything that was sent from this server.</p>
          </div>
        </Link>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <Link to="/settings" className="glass group flex items-center gap-4 p-4 transition-transform duration-300 hover:-translate-y-1">
          <img className="media-art h-20 w-20 shrink-0 rounded-xl object-cover" src="/media/settings.png" alt="" />
          <div className="min-w-0">
            <h3 className="text-base font-medium text-fg">Settings</h3>
            <p className="muted">Sign-in, people, agent and updates.</p>
          </div>
        </Link>

        <Link to="/broadcast" className="glass group flex items-center gap-4 p-4 transition-transform duration-300 hover:-translate-y-1">
          <img className="media-art h-20 w-20 shrink-0 rounded-xl object-cover" src="/media/resume.png" alt="" />
          <div className="min-w-0">
            <h3 className="text-base font-medium text-fg">Resume last broadcast</h3>
            <p className="muted line-clamp-2 break-words">
              {last ? `"${last.message}" - ${timeAgo(last.createdAt)}` : 'Nothing sent yet. Start your first one.'}
            </p>
          </div>
        </Link>
      </div>

      {broadcasts.length > 0 && (
        <div className="glass p-4">
          <h2 className="mb-2 text-base">Recent broadcasts</h2>
          <ul className="divide-y divide-line">
            {broadcasts.slice(0, 5).map((b, i) => (
              <li key={b.id} className="slide-in flex items-center justify-between gap-3 py-2" style={{ ['--i' as string]: i }}>
                <span className="min-w-0 break-words text-sm text-fg">{b.message}</span>
                <span className="flex shrink-0 items-center gap-2"><span className="muted text-xs">{timeAgo(b.createdAt)}</span><StatusBadge status={b.status} /></span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
