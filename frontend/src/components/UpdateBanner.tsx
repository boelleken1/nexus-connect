import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Check, X } from '../lib/icons'
import { api } from '../lib/api'
import type { UpdateInfo } from '../lib/types'
<<<<<<< HEAD
import { useAuth } from '../lib/auth'
import { useShell } from '../lib/shell'
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

const KEY = 'nexus.update.dismissed'
const EVERY_MS = 30 * 60 * 1000

function dismissedVersion(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

export function useUpdate() {
  const [info, setInfo] = useState<UpdateInfo | null>(null)
  const load = useCallback(() => {
    api.get<UpdateInfo>('/api/update').then(setInfo).catch(() => undefined)
  }, [])
  useEffect(() => {
    load()
    const timer = window.setInterval(load, EVERY_MS)
    return () => window.clearInterval(timer)
  }, [load])
  return info
}

<<<<<<< HEAD
function ShellBanner({ shell }: { shell: ReturnType<typeof useShell> }) {
  const { info, install } = shell
  const [problem, setProblem] = useState('')
  const update = info?.update
  if (!update || !['available', 'downloading', 'ready', 'installing', 'restarting'].includes(update.state)) return null
  const working = ['available', 'downloading', 'installing', 'restarting'].includes(update.state)
  const go = () => {
    setProblem('')
    install().catch((e) => setProblem(e instanceof Error ? e.message : 'Could not start the update'))
  }
  return (
    <div className="relative z-10 mx-auto mt-4 w-full max-w-6xl px-4 md:px-8" role="status" aria-live="polite">
      <div className="pill-nav flex flex-wrap items-center gap-x-4 gap-y-2 !rounded-2xl px-4 py-3 md:py-2.5">
        <p className="min-w-0 flex-1 text-sm text-fg">
          <strong>{update.label}</strong>
          {update.version && <span className="text-muted"> - version {update.version}</span>}
          {update.state === 'downloading' && <span className="text-muted"> ({update.progress}%)</span>}
          {problem && <span className="ml-2 text-danger">{problem}</span>}
        </p>
        {update.state === 'ready' && (
          <button className="btn-primary !py-1.5" onClick={go}>
            Restart to update <ArrowRight size={14} />
          </button>
        )}
        {working && update.state === 'downloading' && (
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-edge/20 md:w-48" aria-hidden>
            <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${update.progress}%` }} />
          </div>
        )}
      </div>
    </div>
  )
}

export default function UpdateBanner() {
  const { user } = useAuth()
  const shell = useShell(user?.role === 'owner')
  if (shell.info) return <ShellBanner shell={shell} />
  return <LegacyBanner />
}

function LegacyBanner() {
=======
export default function UpdateBanner() {
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  const info = useUpdate()
  const [hidden, setHidden] = useState<string | null>(dismissedVersion)
  const [open, setOpen] = useState(false)

  if (!info?.available || !info.latest || hidden === info.latest) return null

  const dismiss = () => {
    try {
      localStorage.setItem(KEY, info.latest as string)
    } catch {
      setHidden(info.latest)
      return
    }
    setHidden(info.latest)
  }

  return (
    <div className="relative z-10 mx-auto mt-4 w-full max-w-6xl px-4 md:px-8" style={{ animation: 'drop 0.6s cubic-bezier(.2,.7,.2,1) both' }} role="status">
      <div className={`pill-nav flex flex-wrap items-center gap-x-4 gap-y-2 !rounded-2xl px-4 py-3 md:py-2.5 ${open ? "" : "md:!rounded-full"}`}>
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand text-white">
          <Check size={15} />
        </span>
        <p className="min-w-0 flex-1 text-sm text-fg">
          Version {info.latest} is available. You are on {info.current}.
          {info.notes && (
            <button className="ml-2 text-muted underline underline-offset-2 hover:text-fg" onClick={() => setOpen((o) => !o)}>
              {open ? 'Hide notes' : 'What is new'}
            </button>
          )}
        </p>
        {info.downloadUrl && (
          <a className="btn-primary !py-1.5" href={info.downloadUrl} target="_blank" rel="noopener noreferrer">
            Update <ArrowRight size={14} />
          </a>
        )}
        <button className="btn !px-2.5 !py-1.5" onClick={dismiss} aria-label="Dismiss until the next version" title="Dismiss until the next version">
          <X size={14} />
        </button>
        {open && info.notes && <p className="w-full whitespace-pre-wrap border-t border-edge/20 pt-2 text-sm text-fg">{info.notes}</p>}
      </div>
    </div>
  )
}
