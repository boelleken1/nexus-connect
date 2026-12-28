import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useState } from 'react'
import { Dashboard, History, Monitor, Moon, Radio, Settings, Sun, Trophy, X } from '../lib/icons'
import { useTheme } from '../lib/theme'
import { Avatar } from '../lib/ui'
import ProfileModal from './Profile'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { Mark } from './Effects'
import UpdateBanner from './UpdateBanner'
import { EggProvider, useEggs } from '../eggs/store'
import EggToasts from '../eggs/Toasts'
import Overlays from '../eggs/Overlays'
import { SkinFx } from '../eggs/Fx'

export default function Layout() {
  return (
    <EggProvider>
      <Shell />
    </EggProvider>
  )
}

function RailMorph({ to }: { to: string }) {
  const toBar = to === 'nostalgia'
  return (
    <div className={`rail-morph ${toBar ? 'rail-to-bar' : 'bar-to-rail'} pointer-events-none fixed z-[60] hidden md:block`} aria-hidden="true">
      <span className="rail-morph-mark"><Mark size={38} /></span>
    </div>
  )
}

function Shell() {
  const { user, can } = useAuth()
  const [profile, setProfile] = useState(false)
  const [, setTheme, dark] = useTheme()
  const { wsState, toasts, dismiss, agent } = useLive()
  const location = useLocation()
  const { count, shownSkin, morph, goldPulse } = useEggs()
  const classic = shownSkin === 'nostalgia'

  const items = [
    { to: '/', label: 'Home', icon: Dashboard },
    { to: '/broadcast', label: 'Broadcast', icon: Radio },
    { to: '/history', label: 'History', icon: History },
    { to: '/settings', label: 'Settings', icon: Settings },
    ...(count > 0 ? [{ to: '/achievements', label: 'Achievements', icon: Trophy }] : []),
  ]

  const railLink = ({ isActive }: { isActive: boolean }) =>
    `relative flex h-12 items-center gap-3 overflow-hidden rounded-2xl pl-3 pr-3 transition-all duration-300 hover:translate-x-0.5 active:scale-95 ${
      isActive ? 'bg-brand text-white shadow-md' : 'text-muted hover:bg-surface/20 hover:text-fg'
    }`

  const ws = {
    open: ['bg-signal', 'Live'],
    connecting: ['bg-candle', 'Connecting'],
    closed: ['bg-blood', 'Reconnecting'],
  }[wsState]

  return (
    <div className={`relative z-10 min-h-screen pb-28 transition-[padding] duration-500 ease-out md:pb-10 ${classic ? '' : 'md:pl-24'} ${goldPulse ? 'gold-pulse' : ''}`}>
      <SkinFx />
      <EggToasts />
      <Overlays />
      {morph && <RailMorph to={morph.to} />}
      <aside
        className={`glass group/side fixed inset-y-3 left-3 z-40 ${classic ? '!hidden' : 'hidden'} ${morph && shownSkin === morph.from ? '!invisible' : ''} w-[4.5rem] flex-col justify-between overflow-hidden py-4 transition-[width,box-shadow] duration-300 ease-out hover:w-52 focus-within:w-52 hover:shadow-2xl md:flex`}
        aria-label="Sidebar"
        style={{ animation: 'slideIn 0.6s cubic-bezier(.2,.7,.2,1) both' }}
      >
        <div className="flex flex-col gap-5 px-3">
          <div className="flex items-center gap-3 pl-0.5">
            <span data-egg-logo className="shrink-0 cursor-pointer"><Mark size={38} /></span>
            <span className="whitespace-nowrap text-base font-light tracking-wide text-fg opacity-0 transition-opacity duration-300 group-hover/side:opacity-100 group-focus-within/side:opacity-100">Nexus Connect</span>
          </div>
          <nav className="flex flex-col gap-2" aria-label="Main">
            {items.map(({ to, label, icon: Icon }, i) => (
              <NavLink key={to} to={to} end={to === '/'} className={railLink} aria-label={label}>
                {({ isActive }) => (
                  <>
                    {isActive && <span className="absolute -left-1 top-3 h-6 w-1.5 rounded-full bg-white" style={{ animation: 'pop 0.4s cubic-bezier(.2,1.2,.3,1) both' }} />}
                    <Icon size={20} className="shrink-0" />
                    <span className="whitespace-nowrap text-sm opacity-0 transition-opacity duration-300 group-hover/side:opacity-100 group-focus-within/side:opacity-100" style={{ transitionDelay: `${i * 30}ms` }}>{label}</span>
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="flex flex-col gap-3 px-3">
          <div data-egg-status className="flex items-center gap-3 overflow-hidden rounded-full border border-edge/15 bg-surface/10 px-3.5 py-2 text-xs text-muted" title="Realtime connection and agent">
            <span className={`pulse-dot h-2 w-2 shrink-0 rounded-full ${ws[0]}`} />
            <span className="flex items-center gap-2 whitespace-nowrap opacity-0 transition-opacity duration-300 group-hover/side:opacity-100">
              {ws[1]}
              {can('user') && <Monitor size={14} className={agent.connected ? 'text-signal' : 'text-faint'} />}
            </span>
          </div>
          <button className="flex h-11 items-center gap-3 overflow-hidden rounded-full border border-edge/25 bg-surface/10 pl-3.5 text-sm text-fg transition-all duration-200 hover:bg-surface/20 active:scale-95" onClick={() => setTheme(dark ? 'light' : 'dark')} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}>
            <span className="shrink-0 transition-transform duration-500 hover:rotate-[360deg]">{dark ? <Sun size={16} /> : <Moon size={16} />}</span>
            <span className="whitespace-nowrap opacity-0 transition-opacity duration-300 group-hover/side:opacity-100">{dark ? 'Light mode' : 'Dark mode'}</span>
          </button>
          <button className="flex items-center gap-3 overflow-hidden rounded-full pl-0.5 transition-transform hover:-translate-y-px active:scale-95" onClick={() => setProfile(true)} aria-label="Open your profile">
            <Avatar user={user} size={38} />
            <span className="max-w-[7rem] truncate whitespace-nowrap text-sm text-fg opacity-0 transition-opacity duration-300 group-hover/side:opacity-100">{user?.displayName || user?.username}</span>
          </button>
        </div>
      </aside>

      {classic && (
        <header className={`classic-bar sticky top-0 z-40 hidden items-center gap-6 px-6 md:flex ${morph && shownSkin === morph.from ? '!invisible' : ''}`}>
          <span data-egg-logo className="flex items-center gap-3 py-2">
            <Mark size={40} />
            <span className="text-xl font-semibold tracking-[0.25em] text-fg">NEXUS</span>
          </span>
          <nav className="flex items-stretch gap-1 self-stretch" aria-label="Main">
            {items.map(({ to, label }) => (
              <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `classic-tab flex items-center px-4 text-sm ${isActive ? 'classic-tab-active' : ''}`}>
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <span className="flex items-center gap-2 text-xs text-muted" data-egg-status>
              <span className={`h-2 w-2 rounded-full ${ws[0]}`} />
              {ws[1]}
              {can('user') && <Monitor size={14} className={agent.connected ? 'text-signal' : 'text-faint'} />}
            </span>
            <button className="btn !px-2.5 !py-2" onClick={() => setTheme(dark ? 'light' : 'dark')} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}>
              {dark ? <Sun size={16} /> : <Moon size={16} />}
            </button>
            <button onClick={() => setProfile(true)} aria-label="Open your profile"><Avatar user={user} size={34} /></button>
          </div>
        </header>
      )}

      <header className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 pt-4 md:hidden">
        <div className="flex items-center gap-2.5">
          <span data-egg-logo><Mark size={34} /></span>
          <span className="whitespace-nowrap text-lg font-light tracking-wide text-fg">Nexus Connect</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="flex items-center gap-2 text-xs text-muted">
            <span className={`h-2 w-2 rounded-full ${ws[0]}`} />
            {can('user') && <Monitor size={15} className={agent.connected ? 'text-signal' : 'text-faint'} />}
          </span>
          <button className="btn !px-2.5 !py-2" onClick={() => setTheme(dark ? 'light' : 'dark')} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}>
            {dark ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button onClick={() => setProfile(true)} aria-label="Open your profile">
            <Avatar user={user} size={34} />
          </button>
        </div>
      </header>

      <UpdateBanner />
      <ProfileModal open={profile} onClose={() => setProfile(false)} />

      <main key={location.pathname} className="page-in relative mx-auto w-full min-w-0 max-w-7xl px-4 pt-8 md:px-8">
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
