import { useEffect, useState } from 'react'
import { NexusIcon } from '../lib/icons'
<<<<<<< HEAD
import { IN_APP } from '../lib/api'
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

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
<<<<<<< HEAD
  const [visible, setVisible] = useState(() => !introShown && !seenThisSession() && !reduced() && !IN_APP)
=======
  const [visible, setVisible] = useState(() => !introShown && !seenThisSession() && !reduced())
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  const [leaving, setLeaving] = useState(false)

  useEffect(() => {
    if (!visible) return
    introShown = true
    markSeen()
  }, [visible])

  if (!visible) return null

  const leave = () => {
    if (leaving) return
    setLeaving(true)
    window.setTimeout(() => setVisible(false), 700)
  }

  return (
    <div
<<<<<<< HEAD
      className="fixed inset-0 z-[100] h-screen w-screen cursor-pointer overflow-hidden bg-black"
=======
      className="fixed inset-0 z-[100] flex cursor-pointer items-center justify-center bg-black"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      style={{ opacity: leaving ? 0 : 1, transition: 'opacity 700ms ease' }}
      onClick={leave}
      onKeyDown={leave}
      role="presentation"
    >
      <video
<<<<<<< HEAD
        className="media-art fixed inset-0 h-screen w-screen object-cover"
=======
        className="h-full w-full object-contain"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        src="/startup.mp4"
        autoPlay
        muted
        playsInline
        preload="auto"
        onEnded={leave}
        onError={leave}
      />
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
