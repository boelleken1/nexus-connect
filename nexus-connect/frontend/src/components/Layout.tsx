import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useState } from 'react'
import { History, Monitor, Moon, Radio, Settings, Sun, X } from '../lib/icons'
import { useTheme } from '../lib/theme'
import { Avatar } from '../lib/ui'
import ProfileModal from './Profile'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { Mark } from './Effects'
import UpdateBanner from './UpdateBanner'

export default function Layout() {
  const { user, can } = useAuth()
  const [profile, setProfile] = useState(false)
  const [, setTheme, dark] = useTheme()
  const { wsState, toasts, dismiss, agent } = useLive()
  const location = useLocation()

  const items = [
    { to: '/', label: 'Broadcast', icon: Radio },
    { to: '/history', label: 'History', icon: History },
    { to: '/settings', label: 'Settings', icon: Settings },
  ]

  const link = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 rounded-full px-4 py-2 text-sm transition-all duration-200 hover:-translate-y-px active:scale-95 ${
      isActive ? 'bg-surface/25 text-fg shadow-sm' : 'text-muted hover:bg-surface/10 hover:text-fg'
    }`

  const ws = {
    open: ['bg-signal', 'Live'],
    connecting: ['bg-candle', 'Connecting'],
    closed: ['bg-blood', 'Reconnecting'],
  }[wsState]


  return (
    <div className="relative z-10 min-h-screen pb-28 md:pb-10">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 pt-5 md:px-8" style={{ animation: 'rise 0.6s cubic-bezier(.2,.7,.2,1) both' }}>
        <div className="flex items-center gap-2.5">
          <Mark size={36} />
          <span className="hidden whitespace-nowrap text-lg font-light tracking-wide text-fg min-[420px]:inline">Nexus Connect</span>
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

        <div className="flex min-w-0 items-center gap-2 sm:gap-3">
          {can('broadcaster') && (
            <span className="flex items-center gap-2 text-xs text-muted" title={agent.connected ? 'Your Windows desktop agent is connected' : 'No desktop agent connected for your account'}>
              <Monitor size={15} className={agent.connected ? 'text-signal' : 'text-faint'} />
              <span className="hidden xl:inline">{agent.connected ? 'Agent connected' : 'Agent offline'}</span>
            </span>
          )}
          <span className="pill-nav flex items-center gap-2 px-3 py-1.5 text-xs text-fg" title="Realtime connection">
            <span className={`h-2 w-2 shrink-0 rounded-full ${ws[0]}`} /> <span className="hidden min-[400px]:inline">{ws[1]}</span>
          </span>
          <button className="btn !px-2.5 !py-2" onClick={() => setTheme(dark ? 'light' : 'dark')} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'} title={dark ? 'Light mode' : 'Dark mode'}>
            {dark ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button className="pill-nav flex items-center gap-2 py-1 pl-1 pr-3 transition-transform hover:-translate-y-px active:scale-95" onClick={() => setProfile(true)} aria-label="Open your profile" title="Your profile">
            <Avatar user={user} size={30} />
            <span className="hidden max-w-[8rem] truncate text-sm text-fg lg:inline">{user?.displayName || user?.username}</span>
          </button>
        </div>
      </header>

      <UpdateBanner />
      <ProfileModal open={profile} onClose={() => setProfile(false)} />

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
              `flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-full py-1.5 text-[11px] transition-all duration-200 active:scale-95 ${isActive ? 'bg-surface/25 text-fg' : 'text-muted'}`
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
            className={`pointer-events-auto flex items-start justify-between gap-2 rounded-2xl border p-3 text-sm text-fg shadow-lg backdrop-blur-md ${
              t.tone === 'bad' ? 'border-blood/50' : t.tone === 'good' ? 'border-signal/50' : 'border-edge/25'
            }`}
            style={{ background: 'var(--toast)', animation: 'rise 0.35s cubic-bezier(.2,.7,.2,1) both' }}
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
