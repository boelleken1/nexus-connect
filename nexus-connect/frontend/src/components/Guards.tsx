import { ReactNode, useEffect, useState } from 'react'
import { NexusIcon } from '../lib/icons'
import { IN_APP } from '../lib/api'

const LOCK = 'nexus-connect-window'
let acquired = false
export const MIN_WIDTH = 900
export const MIN_HEIGHT = 600

function Screen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="fixed inset-0 z-[200] flex items-center justify-center p-6" style={{ background: 'var(--page)' }}>
      <div className="glass w-full max-w-sm space-y-4 p-7 text-center">
        <span className="logo-tile mx-auto flex h-14 w-14 items-center justify-center rounded-2xl text-white">
          <NexusIcon size={30} />
        </span>
        <h1 className="!text-2xl">{title}</h1>
        {children}
      </div>
    </div>
  )
}

export function SingleWindow({ children }: { children: ReactNode }) {
  const [blocked, setBlocked] = useState(false)
  const [nonce, setNonce] = useState(0)

  useEffect(() => {
    const locks = (navigator as Navigator & { locks?: LockManager }).locks
    if (!locks) return
    if (acquired) {
      setBlocked(false)
      return
    }
    let alive = true
    let attempts = 0
    const take = (steal: boolean) => {
      locks
        .request(LOCK, steal ? { steal: true } : { ifAvailable: true }, (lock) => {
          if (!lock) {
            if (alive) setBlocked(true)
            return undefined
          }
          acquired = true
          if (alive) setBlocked(false)
          return new Promise<void>(() => undefined)
        })
        .catch(() => {
          acquired = false
          setBlocked(true)
        })
    }
    const probe = () => {
      locks
        .query()
        .then((state) => {
          const held = (state.held ?? []).some((l) => l.name === LOCK)
          if (!alive) return
          if (!held) {
            take(false)
          } else if (nonce > 0) {
            take(true)
          } else if (attempts < 6) {
            attempts += 1
            window.setTimeout(probe, 250)
          } else {
            setBlocked(true)
          }
        })
        .catch(() => undefined)
    }
    probe()
    return () => {
      alive = false
    }
  }, [nonce])

  if (blocked) {
    return (
      <Screen title="Already open">
        <p className="muted">Nexus Connect is already open in another window. Use that one, or switch to this one.</p>
        <button className="btn-primary w-full" onClick={() => setNonce((n) => n + 1)}>
          Use this window
        </button>
      </Screen>
    )
  }
  return <>{children}</>
}

export function MinSize({ children }: { children: ReactNode }) {
  const [small, setSmall] = useState(false)

  useEffect(() => {
    if (!IN_APP) return
    const check = () => {
      const tooSmall = window.innerWidth < MIN_WIDTH || window.innerHeight < MIN_HEIGHT
      if (tooSmall) {
        try {
          window.resizeTo(Math.max(window.outerWidth, MIN_WIDTH + (window.outerWidth - window.innerWidth)), Math.max(window.outerHeight, MIN_HEIGHT + (window.outerHeight - window.innerHeight)))
        } catch {
          setSmall(true)
        }
      }
      setSmall(window.innerWidth < MIN_WIDTH || window.innerHeight < MIN_HEIGHT)
    }
    check()
    window.addEventListener('resize', check)
    return () => window.removeEventListener('resize', check)
  }, [])

  return (
    <>
      {children}
      {small && (
        <Screen title="Make the window bigger">
          <p className="muted">
            Nexus Connect needs a window of at least {MIN_WIDTH} by {MIN_HEIGHT} pixels. Drag the window edges or maximize it.
          </p>
        </Screen>
      )}
    </>
  )
}
