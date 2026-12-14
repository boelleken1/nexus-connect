import { useEffect, useState } from 'react'
import { NexusIcon } from '../lib/icons'

const reduced = () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function Backdrop() {
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      <div className="absolute inset-0" style={{ backgroundImage: 'repeating-linear-gradient(90deg, var(--stripe) 0, var(--stripe) 1px, transparent 1px, transparent 7px)' }} />
      <div className="absolute left-[18%] top-[8%] h-[62vh] w-[46vw] animate-drift rounded-full blur-3xl" style={{ background: 'radial-gradient(closest-side, var(--glow), transparent)', mixBlendMode: 'screen' }} />
      <div className="absolute -right-[10%] bottom-[-14%] h-[60vh] w-[50vw] rounded-full blur-3xl" style={{ background: 'radial-gradient(closest-side, var(--glow2), transparent)' }} />
    </div>
  )
}

let introShown = false

function seenThisSession() {
  try {
    return sessionStorage.getItem('nexus.intro') === '1'
  } catch {
    return false
  }
}

function markSeen() {
  try {
    sessionStorage.setItem('nexus.intro', '1')
  } catch {
    return
  }
}

export function Intro() {
  const [visible, setVisible] = useState(() => !introShown && !seenThisSession() && !reduced())
  const [leaving, setLeaving] = useState(false)

  useEffect(() => {
    if (!visible) return
    introShown = true
    markSeen()
<<<<<<< HEAD
    const t1 = window.setTimeout(() => setLeaving(true), 1500)
    const t2 = window.setTimeout(() => setVisible(false), 2100)
    return () => {
      window.clearTimeout(t1)
      window.clearTimeout(t2)
    }
=======
>>>>>>> 1754911 (Nexus Connect v0.1.4)
  }, [visible])

  if (!visible) return null

<<<<<<< HEAD
  const skip = () => {
    setLeaving(true)
    window.setTimeout(() => setVisible(false), 400)
=======
  const leave = () => {
    if (leaving) return
    setLeaving(true)
    window.setTimeout(() => setVisible(false), 700)
>>>>>>> 1754911 (Nexus Connect v0.1.4)
  }

  return (
    <div
<<<<<<< HEAD
      className="fixed inset-0 z-[100] flex cursor-pointer items-center justify-center"
      style={{
        background: 'linear-gradient(160deg, #4d0187 0%, #1e023b 70%, #0d0120 100%)',
        opacity: leaving ? 0 : 1,
        transform: leaving ? 'scale(1.04)' : 'none',
        transition: 'opacity 600ms ease, transform 600ms ease',
      }}
      onClick={skip}
      onKeyDown={skip}
      role="presentation"
    >
      <div className="relative flex flex-col items-center gap-7 text-white">
        <div className="relative flex h-28 w-28 items-center justify-center">
          <span className="absolute inset-0 animate-ring rounded-full border border-white/40" />
          <span className="absolute inset-0 animate-ring rounded-full border border-white/30" style={{ animationDelay: '0.9s' }} />
          <span className="absolute -inset-10 rounded-full blur-2xl" style={{ background: 'radial-gradient(closest-side, rgba(163,5,245,0.7), transparent)', animation: 'fade 0.9s ease both' }} />
          <NexusIcon size={96} className="relative" style={{ animation: 'rise 0.8s 0.1s cubic-bezier(.2,.7,.2,1) both' }} />
        </div>
        <p className="text-2xl font-light tracking-[0.28em]" style={{ animation: 'rise 0.7s 0.55s cubic-bezier(.2,.7,.2,1) both' }}>
          NEXUS CONNECT
        </p>
      </div>
=======
      className="fixed inset-0 z-[100] flex cursor-pointer items-center justify-center bg-black"
      style={{ opacity: leaving ? 0 : 1, transition: 'opacity 700ms ease' }}
      onClick={leave}
      onKeyDown={leave}
      role="presentation"
    >
      <video
        className="h-full w-full object-contain"
        src="/startup.mp4"
        autoPlay
        muted
        playsInline
        preload="auto"
        onEnded={leave}
        onError={leave}
      />
>>>>>>> 1754911 (Nexus Connect v0.1.4)
    </div>
  )
}

export function useRipple() {
  useEffect(() => {
    const onDown = (e: PointerEvent) => {
      const target = (e.target as HTMLElement | null)?.closest<HTMLElement>('.btn, .btn-primary, .btn-danger')
      if (!target || (target as HTMLButtonElement).disabled || reduced()) return
      const rect = target.getBoundingClientRect()
      const size = Math.max(rect.width, rect.height) * 2
      const dot = document.createElement('span')
      dot.className = 'ripple'
      dot.style.width = dot.style.height = `${size}px`
      dot.style.left = `${e.clientX - rect.left - size / 2}px`
      dot.style.top = `${e.clientY - rect.top - size / 2}px`
      target.appendChild(dot)
      dot.addEventListener('animationend', () => dot.remove(), { once: true })
      window.setTimeout(() => dot.remove(), 900)
    }
    document.addEventListener('pointerdown', onDown, true)
    return () => document.removeEventListener('pointerdown', onDown, true)
  }, [])
}

export function Mark({ size = 36 }: { size?: number }) {
  return (
    <span className="logo-tile flex shrink-0 items-center justify-center rounded-xl text-white" style={{ width: size, height: size }}>
      <NexusIcon size={Math.round(size * 0.62)} />
    </span>
  )
}
