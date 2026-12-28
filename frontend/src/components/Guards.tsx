import { ReactNode, useEffect, useState } from 'react'
import { NexusIcon } from '../lib/icons'
import { IN_APP } from '../lib/api'

const LOCK = 'nexus-connect-window'
let acquired = false
<<<<<<< HEAD
export const MIN_WIDTH = 640
export const MIN_HEIGHT = 440
=======
export const MIN_WIDTH = 900
export const MIN_HEIGHT = 600
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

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
<<<<<<< HEAD
  const [dismissed, setDismissed] = useState(false)

  useEffect(() => {
    if (!IN_APP) return
    let timer = 0
    const check = () => {
      window.clearTimeout(timer)
      timer = window.setTimeout(() => {
        const maximized = window.outerWidth >= window.screen.availWidth - 16 && window.outerHeight >= window.screen.availHeight - 16
        setSmall(!maximized && (window.innerWidth < MIN_WIDTH || window.innerHeight < MIN_HEIGHT))
      }, 400)
    }
    check()
    window.addEventListener('resize', check)
    return () => {
      window.clearTimeout(timer)
      window.removeEventListener('resize', check)
    }
=======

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
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  }, [])

  return (
    <>
      {children}
<<<<<<< HEAD
      {small && !dismissed && (
        <Screen title="Make the window bigger">
          <p className="muted">
            Nexus Connect works best in a window at least {MIN_WIDTH} by {MIN_HEIGHT} pixels. Drag the window edges or maximize it.
          </p>
          <button className="btn w-full" onClick={() => setDismissed(true)}>
            Continue anyway
          </button>
=======
      {small && (
        <Screen title="Make the window bigger">
          <p className="muted">
            Nexus Connect needs a window of at least {MIN_WIDTH} by {MIN_HEIGHT} pixels. Drag the window edges or maximize it.
          </p>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        </Screen>
      )}
    </>
  )
}
