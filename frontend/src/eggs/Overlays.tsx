import { ReactNode, useEffect, useRef, useState } from 'react'
import { api } from '../lib/api'
import { useLive } from '../lib/live'
import { X } from '../lib/icons'
import { Mark } from '../components/Effects'
import { Skeleton } from '../lib/ui'
import { BY_ID, VERSION_HISTORY } from './catalog'
import { MatrixRain } from './Fx'
import { OverlayName, useEggs } from './store'

export const FINAL_MESSAGE = {
  from: 'Walter and ZT.Postal',
  lines: [
    'You found every secret in Nexus Connect.',
    'Thank you for testing it this closely.',
  ],
}

export const FORGOTTEN_MESSAGE = 'You held the copyright line for five seconds. Nobody is meant to do that. Thanks for reading the small print.'

const HOW: Record<string, string> = {
  retro_revival: 'You typed "retro" while not in a text field.',
  konami_secret: 'You entered the Konami code with the arrow keys, then B and A.',
  curious_explorer: 'You clicked the version number in About ten times in a row.',
  developers_access: 'You typed "dev" while not in a text field.',
  ghost_in_the_machine: 'You clicked the connection status in the agent three times while it was connected.',
  forgotten_message: 'You held the copyright line in About for five seconds.',
  the_matrix: 'You pressed Shift+Alt+N, Shift+Alt+E and Shift+Alt+O in that order.',
  digital_archaeologist: 'You found the small dot next to the copyright line in About.',
  beyond_the_application: 'You clicked the status pill in the sidebar four times, and the agent title five times.',
  final_secret: 'You collected the eleven symbols and entered the code they spell.',
  digital_time_traveller: 'You opened the oldest entry in Version history and picked the original logo.',
}

function About({ id }: { id: string }) {
  const a = BY_ID[id]
  if (!a) return null
  return (
    <div className="mt-3 rounded-xl border border-white/10 bg-black/30 px-4 py-3 text-left text-xs leading-5 text-white/75">
      <p className="font-medium text-white/90">{a.name} <span className="font-normal text-white/50">({a.rarity})</span></p>
      <p>{HOW[id]}</p>
      <p>Reward: {a.reward}</p>
    </div>
  )
}

function Frame({ children, onClose, tone = 'bg-black/80', autoClose, about }: { children: ReactNode; onClose: () => void; tone?: string; autoClose?: number; about?: string }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    const timer = autoClose ? window.setTimeout(onClose, autoClose) : 0
    return () => {
      window.removeEventListener('keydown', onKey)
      window.clearTimeout(timer)
    }
  }, [onClose, autoClose])
  const pressed = useRef(false)
  return (
    <div className={`egg-overlay fixed inset-0 z-[80] flex items-center justify-center p-4 backdrop-blur-sm ${tone}`} onMouseDown={(e) => { pressed.current = e.target === e.currentTarget }} onClick={(e) => { if (e.target === e.currentTarget && pressed.current) onClose() }} role="dialog" aria-modal="true">
      <div className="relative max-h-[92vh] w-full max-w-lg overflow-y-auto">
        {children}
        {about && <About id={about} />}
      </div>
      <button className="absolute right-4 top-4 z-[90] rounded-full border border-white/30 p-2 text-white/80 hover:text-white" onClick={onClose} aria-label="Close">
        <X size={18} />
      </button>
    </div>
  )
}

function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-edge/25 p-6 text-center text-fg shadow-2xl ${className}`} style={{ background: 'var(--toast)' }}>{children}</div>
}

function Typed({ lines, speed = 28 }: { lines: string[]; speed?: number }) {
  const [shown, setShown] = useState(0)
  const total = lines.join('\n').length
  useEffect(() => {
    if (shown >= total) return
    const t = window.setTimeout(() => setShown((n) => n + 1), speed)
    return () => window.clearTimeout(t)
  }, [shown, total, speed])
  return <pre className="whitespace-pre-wrap break-words text-left font-mono text-sm leading-6">{lines.join('\n').slice(0, shown)}<span className="egg-caret">_</span></pre>
}

function Retro({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} tone="bg-black/85" autoClose={14000} about="retro_revival">
      <div className="egg-crt rounded-lg border-2 border-[#ffb000]/70 p-6 text-[#ffb000]">
        <Typed lines={['NEXUS CONNECT BIOS v0.1', 'MEMORY CHECK ........ OK', 'AGENT LINK .......... CHECKED SEPARATELY', 'LOADING RETRO INTERFACE ...', '', 'Esc to close.']} />
      </div>
    </Frame>
  )
}

function Konami({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} tone="bg-[#05030f]" autoClose={5200} about="konami_secret">
      <div className="text-center font-mono text-[#7df0d3]">
        <div className="egg-pixel mx-auto mb-5 h-20 w-20 rounded-md" />
        <p className="mb-4 text-xl tracking-[0.4em]">NEXUS CONNECT</p>
        <div className="mx-auto h-3 w-64 border border-[#7df0d3]/70 p-0.5">
          <div className="egg-load h-full bg-[#7df0d3]" />
        </div>
        <p className="mt-3 text-xs opacity-70">PRESS START</p>
      </div>
    </Frame>
  )
}

function Credits({ onClose }: { onClose: () => void }) {
  const lines = ['Nexus Connect', 'A broadcast app for Emergency Hamburg private servers', '', 'Interface: React, TypeScript, Vite, Tailwind', 'Server: Python, FastAPI, MongoDB', 'Agent: Python and Tk, for Windows', 'Updates: Velopack', '', 'Thanks for testing.']
  return (
    <Frame onClose={onClose} tone="bg-black/85" autoClose={16000} about="curious_explorer">
      <div className="egg-credits-window relative h-[22rem] overflow-hidden text-center text-white">
        <div className="egg-credits space-y-3">
          {lines.map((l, i) => (
            <p key={i} className={i === 0 ? 'text-3xl font-light' : 'text-sm text-white/80'}>{l || '\u00a0'}</p>
          ))}
        </div>
      </div>
    </Frame>
  )
}

function fmtUptime(s: number) {
  const d = Math.floor(s / 86400)
  const h = Math.floor((s % 86400) / 3600)
  const m = Math.floor((s % 3600) / 60)
  return `${d ? `${d}d ` : ''}${h}h ${m}m ${s % 60}s`
}

interface Info {
  version: string
  uptimeSeconds: number
  status: string
  realtimeConnections: number
  modules: { name: string; active: boolean }[]
}

function Dev({ onClose }: { onClose: () => void }) {
  const { wsState, agent } = useLive()
  const [info, setInfo] = useState<Info | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let alive = true
    const load = () => api.get<Info>('/api/system/info').then((i) => alive && setInfo(i)).catch(() => alive && setFailed(true))
    void load()
    const t = window.setInterval(load, 5000)
    return () => {
      alive = false
      window.clearInterval(t)
    }
  }, [])
  return (
    <Frame onClose={onClose} about="developers_access">
      <Card className="text-left font-mono text-sm">
        <p className="mb-3 text-xs uppercase tracking-widest text-muted">Developer information</p>
        {failed && <p className="text-blood">Could not read system information.</p>}
        {!info && !failed && <div className="space-y-2"><Skeleton className="h-4 w-1/2" /><Skeleton className="h-4 w-2/3" /></div>}
        {info && (
          <dl className="space-y-1.5">
            <div className="flex justify-between gap-4"><dt className="text-muted">Version</dt><dd>{info.version}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-muted">Uptime</dt><dd>{fmtUptime(info.uptimeSeconds)}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-muted">System</dt><dd className={info.status === 'ok' ? 'text-signal' : 'text-candle'}>{info.status}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-muted">Realtime (this tab)</dt><dd>{wsState}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-muted">Agent (your account)</dt><dd className={agent.connected ? 'text-signal' : 'text-faint'}>{agent.connected ? 'connected' : 'offline'}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-muted">Open connections</dt><dd>{info.realtimeConnections}</dd></div>
            <div className="pt-2 text-xs uppercase tracking-widest text-muted">Modules</div>
            {info.modules.map((m) => (
              <div key={m.name} className="flex items-center justify-between gap-4"><dt>{m.name}</dt><dd className={m.active ? 'text-signal' : 'text-faint'}>{m.active ? 'active' : 'idle'}</dd></div>
            ))}
          </dl>
        )}
      </Card>
    </Frame>
  )
}

function Ghost({ onClose }: { onClose: () => void }) {
  const { agent } = useLive()
  return (
    <Frame onClose={onClose} about="ghost_in_the_machine" autoClose={9000}>
      <Card>
        <div className="egg-link mx-auto my-4 flex items-center justify-center gap-0">
          <Mark size={64} />
          <span className="egg-wire h-0.5 w-24 bg-accent" />
          <Mark size={64} />
        </div>
        <p className="text-sm font-medium">App and agent, linked.</p>
        <p className="muted mt-1">{agent.connected ? 'The agent is connected to your account right now.' : 'The agent is not connected to your account right now.'}</p>
      </Card>
    </Frame>
  )
}

function Forgotten({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} about="forgotten_message">
      <Card>
        <svg className="egg-bottle mx-auto mb-4" width="120" height="110" viewBox="0 0 120 110" fill="none" aria-hidden="true">
          <path d="M0 78c20-10 30 10 60 0s40 10 60 0" stroke="currentColor" strokeOpacity="0.45" strokeWidth="2" />
          <g transform="rotate(-18 60 52)">
            <rect x="44" y="30" width="32" height="40" rx="12" stroke="currentColor" strokeWidth="2" />
            <rect x="52" y="20" width="16" height="12" rx="3" stroke="currentColor" strokeWidth="2" />
            <path d="M52 48h16M52 56h10" stroke="#ffc46b" strokeWidth="2" strokeLinecap="round" />
          </g>
        </svg>
        <p className="text-sm text-fg">{FORGOTTEN_MESSAGE}</p>
      </Card>
    </Frame>
  )
}

function Matrix({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} tone="bg-black/70" autoClose={15000} about="the_matrix">
      <MatrixRain />
      <div className="relative z-[2] text-center font-mono text-[#18e06a]">
        <p className="text-2xl tracking-widest">WAKE UP, NEXUS</p>
        <p className="mt-2 text-xs opacity-70">Esc to close</p>
      </div>
    </Frame>
  )
}

export function Timeline({ onClose }: { onClose: () => void }) {
  const [open, setOpen] = useState('first')
  return (
    <Frame onClose={onClose} about="digital_archaeologist">
      <Card className="text-left">
        <p className="mb-4 text-xs uppercase tracking-widest text-muted">Timeline</p>
        <ol className="relative space-y-1 border-l border-edge/30 pl-5">
          {[...VERSION_HISTORY].reverse().map((v, i) => (
            <li key={v.id} className="slide-in relative" style={{ ['--i' as string]: i }}>
              <span className={`absolute -left-[1.55rem] top-3 h-2.5 w-2.5 rounded-full ${open === v.id ? 'bg-candle' : 'bg-brand'}`} />
              <button className="w-full rounded-xl px-2 py-2 text-left hover:bg-surface/10" onClick={() => setOpen(v.id)} aria-expanded={open === v.id}>
                <span className="block text-sm font-medium text-fg">{v.title}</span>
                {v.date && <span className="text-xs text-muted">{v.date}</span>}
                {open === v.id && <span className="muted mt-1 block">{v.detail}</span>}
              </button>
            </li>
          ))}
        </ol>
      </Card>
    </Frame>
  )
}

function Beyond({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} about="beyond_the_application" autoClose={9000}>
      <Card>
        <div className="egg-merge relative mx-auto my-6 h-20 w-40">
          <span className="egg-left absolute left-0 top-2"><Mark size={64} /></span>
          <span className="egg-right absolute right-0 top-2"><Mark size={64} /></span>
        </div>
        <p className="text-sm font-medium">Connected Beyond</p>
        <p className="muted mt-1">One half of the secret was in the app, the other in the agent.</p>
      </Card>
    </Frame>
  )
}

function Final({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} tone="bg-black/85" about="final_secret">
      <div className="egg-gold-card rounded-2xl border border-[#e6b84a]/60 p-7 text-center text-[#f6e3a8] shadow-2xl" style={{ background: 'linear-gradient(160deg, #1a1405, #0c0a06)' }}>
        <div className="egg-badge mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full border-2 border-[#e6b84a] text-3xl text-[#e6b84a]">★</div>
        <p className="text-xs uppercase tracking-[0.3em] text-[#e6b84a]">The One Who Found Everything</p>
        <div className="mt-4 space-y-2">
          {FINAL_MESSAGE.lines.map((l) => <p key={l} className="text-sm">{l}</p>)}
        </div>
        <p className="mt-4 text-sm text-[#e6b84a]">{FINAL_MESSAGE.from}</p>
      </div>
    </Frame>
  )
}

function Nostalgia({ onClose }: { onClose: () => void }) {
  return (
    <Frame onClose={onClose} tone="bg-[#01143c]" autoClose={4200} about="digital_time_traveller">
      <div className="egg-splash flex flex-col items-center text-center">
        <img src="/archive/nexus-original.jpg" alt="The original Nexus logo" className="h-64 w-64 rounded-2xl object-cover" />
      </div>
    </Frame>
  )
}

function TimeTravel({ onClose }: { onClose: () => void }) {
  const { showOverlay } = useEggs()
  useEffect(() => {
    const t = window.setTimeout(() => showOverlay('archive'), 3600)
    return () => window.clearTimeout(t)
  }, [showOverlay])
  return (
    <Frame onClose={onClose} tone="bg-[#05030f]">
      <p className="egg-fadein text-center text-xl font-light leading-relaxed text-white">Every version has a story. Do you remember where we started?</p>
    </Frame>
  )
}

const ARCHIVE_LOGOS = [
  { id: 'purple', src: '/nexus-logo.png', alt: 'A purple N logo', rot: '-3deg' },
  { id: 'original', src: '/archive/nexus-original.jpg', alt: 'A faceted pink and blue N logo with the word NEXUS', rot: '2deg' },
  { id: 'halloween', src: '/archive/nexus-halloween.jpg', alt: 'A Halloween themed N logo', rot: '-1.5deg' },
]

function Archive({ onClose }: { onClose: () => void }) {
  const { unlock } = useEggs()
  const [wrong, setWrong] = useState<string | null>(null)
  const [found, setFound] = useState(false)
  const pick = async (id: string) => {
    if (id !== 'original') {
      setWrong(id)
      window.setTimeout(() => setWrong(null), 700)
      return
    }
    setFound(true)
    await unlock('digital_time_traveller')
    window.setTimeout(onClose, 1400)
  }
  return (
    <Frame onClose={onClose} tone="bg-[#0b0820]">
      <div className="egg-archive rounded-2xl border border-white/15 bg-[#12102e] p-6 text-white shadow-2xl">
        <p className="text-xs uppercase tracking-[0.3em] text-white/50">Nexus archive</p>
        <h2 className="mt-1 text-xl font-light !text-white">Where Nexus started</h2>
        <p className="mt-1 text-sm text-white/60">Three logos from the history of this app. One of them is the first.</p>
        <div className="mt-5 grid grid-cols-3 gap-3">
          {ARCHIVE_LOGOS.map((l) => (
            <button key={l.id} type="button" onClick={() => void pick(l.id)} aria-label={l.alt} className={`overflow-hidden rounded-xl border border-white/15 transition-transform duration-200 hover:scale-105 ${wrong === l.id ? 'egg-shake border-blood' : ''} ${found && l.id === 'original' ? 'scale-110 border-[#ce1c97]' : ''}`} style={{ transform: found ? undefined : `rotate(${l.rot})` }}>
              <img src={l.src} alt="" className="aspect-square w-full object-cover" />
            </button>
          ))}
        </div>
        <p className="mt-4 h-5 text-center text-sm text-white/70" role="status">{found ? 'That is the original logo.' : wrong ? 'Not that one.' : ''}</p>
      </div>
    </Frame>
  )
}

const MAP: Record<OverlayName, (p: { onClose: () => void }) => JSX.Element | null> = {
  golden: () => null,
  retro: Retro,
  konami: Konami,
  credits: Credits,
  dev: Dev,
  ghost: Ghost,
  forgotten: Forgotten,
  matrix: Matrix,
  timeline: Timeline,
  beyond: Beyond,
  final: Final,
  archive: Archive,
  timetravel: TimeTravel,
  nostalgia: Nostalgia,
}

export default function Overlays() {
  const { overlay, closeOverlay } = useEggs()
  if (!overlay) return null
  const View = MAP[overlay]
  return <View key={overlay} onClose={closeOverlay} />
}
