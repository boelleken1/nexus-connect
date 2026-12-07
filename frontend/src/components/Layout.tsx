import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { History, LayoutDashboard, LogOut, Monitor, Radio, Server, Settings, TerminalSquare, X } from '../lib/icons'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { Mark } from './Effects'
import UpdateBanner from './UpdateBanner'

export default function Layout() {
  const { user, logout, can } = useAuth()
  const { wsState, toasts, dismiss, agent, servers } = useLive()
  const location = useLocation()

  const items = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/broadcast', label: 'Broadcast', icon: Radio },
    { to: '/servers', label: 'Servers', icon: Server },
    { to: '/history', label: 'History', icon: History },
    { to: '/settings', label: 'Settings', icon: Settings },
    ...(can('developer') ? [{ to: '/developer', label: 'Developer', icon: TerminalSquare }] : []),
  ]

  const link = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 rounded-full px-4 py-2 text-sm transition-all duration-200 hover:-translate-y-px active:scale-95 ${
      isActive ? 'bg-white/90 text-[#2b1a78] shadow-sm' : 'text-zinc-200 hover:bg-white/15 hover:text-white'
    }`

  const ws = {
    open: ['bg-signal', 'Live'],
    connecting: ['bg-candle', 'Connecting'],
    closed: ['bg-blood', 'Reconnecting'],
  }[wsState]

  const usesAgent = servers.some((s) => s.delivery === 'agent')
  const initial = (user?.username ?? '?').slice(0, 1).toUpperCase()

  return (
    <div className="relative z-10 min-h-screen pb-28 md:pb-10">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 pt-5 md:px-8" style={{ animation: 'rise 0.6s cubic-bezier(.2,.7,.2,1) both' }}>
        <div className="flex items-center gap-2.5">
          <Mark size={30} />
          <span className="whitespace-nowrap text-lg font-light tracking-wide text-white">Nexus Connect</span>
        </div>

        <nav className="pill-nav hidden items-center gap-1 p-1.5 md:flex" aria-label="Main">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={link}>
              <Icon size={16} />
              <span className="hidden lg:inline">{label}</span>
              <span className="lg:hidden sr-only">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          {can('broadcaster') && usesAgent && (
            <span className="flex items-center gap-2 text-xs text-zinc-300" title={agent.connected ? 'Your Windows desktop agent is connected' : 'No desktop agent connected for your account'}>
              <Monitor size={15} className={agent.connected ? 'text-signal' : 'text-zinc-500'} />
              <span className="hidden xl:inline">{agent.connected ? 'Agent connected' : 'Agent offline'}</span>
            </span>
          )}
          <span className="pill-nav flex items-center gap-2 px-3 py-1.5 text-xs text-zinc-100" title="Realtime connection">
            <span className={`h-2 w-2 rounded-full ${ws[0]}`} /> {ws[1]}
          </span>
          <div className="pill-nav hidden items-center gap-2 py-1 pl-1 pr-1 md:flex">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-white/90 text-sm font-medium text-[#2b1a78]">{initial}</span>
            <span className="hidden max-w-[7rem] truncate text-sm text-white xl:inline">{user?.username}</span>
            <button className="btn !px-2.5 !py-1.5" onClick={() => void logout()} aria-label="Sign out" title="Sign out">
              <LogOut size={15} />
            </button>
          </div>
          <button className="btn md:hidden !px-3" onClick={() => void logout()} aria-label="Sign out">
            <LogOut size={15} />
          </button>
        </div>
      </header>

      <UpdateBanner />

      <main key={location.pathname} className="page-in relative mx-auto w-full min-w-0 max-w-6xl px-4 pt-8 md:px-8">
        <Outlet />
      </main>

      <nav className="pill-nav fixed inset-x-3 bottom-3 z-40 flex justify-around p-1.5 md:hidden" aria-label="Main">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-full py-1.5 text-[11px] transition-all duration-200 active:scale-95 ${isActive ? 'bg-white/90 text-[#2b1a78]' : 'text-zinc-200'}`
            }
          >
            <Icon size={17} />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="pointer-events-none fixed bottom-24 right-4 z-50 flex w-72 flex-col gap-2 md:bottom-6" aria-live="polite">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start justify-between gap-2 rounded-2xl border bg-[#2a1a74]/90 p-3 text-sm backdrop-blur-md ${
              t.tone === 'bad' ? 'border-blood/50 text-red-100' : t.tone === 'good' ? 'border-signal/50 text-emerald-100' : 'border-white/25 text-zinc-50'
            }`}
            style={{ animation: 'rise 0.35s cubic-bezier(.2,.7,.2,1) both' }}
          >
            {t.text}
            <button onClick={() => dismiss(t.id)} aria-label="Dismiss">
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
