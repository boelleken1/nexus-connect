import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Check, X } from '../lib/icons'
import { api } from '../lib/api'
import type { UpdateInfo } from '../lib/types'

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

export default function UpdateBanner() {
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
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#efe6ff] text-[#2b1a78]">
          <Check size={15} />
        </span>
        <p className="min-w-0 flex-1 text-sm text-white">
          Version {info.latest} is available. You are on {info.current}.
          {info.notes && (
            <button className="ml-2 text-zinc-300 underline underline-offset-2 hover:text-white" onClick={() => setOpen((o) => !o)}>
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
        {open && info.notes && <p className="w-full whitespace-pre-wrap border-t border-white/20 pt-2 text-sm text-zinc-200">{info.notes}</p>}
      </div>
    </div>
  )
}
