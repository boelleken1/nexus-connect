import { useEffect, useState } from 'react'
import { NexusMark } from '../lib/icons'

const reduced = () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

export function Backdrop() {
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      <div
        className="absolute -left-[8%] top-[18%] h-[62vh] w-[58vw] animate-drift rounded-full opacity-70 blur-3xl"
        style={{ background: 'radial-gradient(closest-side, rgba(255,186,92,0.55), rgba(255,150,80,0.18) 60%, transparent)' }}
      />
      <div
        className="absolute -right-[10%] -top-[12%] h-[55vh] w-[45vw] rounded-full opacity-60 blur-3xl"
        style={{ background: 'radial-gradient(closest-side, rgba(190,160,255,0.55), transparent)' }}
      />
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
    const t1 = window.setTimeout(() => setLeaving(true), 1500)
    const t2 = window.setTimeout(() => setVisible(false), 2100)
    return () => {
      window.clearTimeout(t1)
      window.clearTimeout(t2)
    }
  }, [visible])

  if (!visible) return null

  const skip = () => {
    setLeaving(true)
    window.setTimeout(() => setVisible(false), 400)
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex cursor-pointer items-center justify-center"
      style={{
        background: 'linear-gradient(140deg, #2a1a82 0%, #4a2dbb 55%, #6a49df 100%)',
        opacity: leaving ? 0 : 1,
        transform: leaving ? 'scale(1.04)' : 'none',
        transition: 'opacity 600ms ease, transform 600ms ease',
      }}
      onClick={skip}
      onKeyDown={skip}
      role="presentation"
    >
      <div className="relative flex flex-col items-center gap-6">
        <div className="relative flex h-28 w-28 items-center justify-center">
          <span className="absolute inset-0 animate-ring rounded-full border border-white/40" />
          <span className="absolute inset-0 animate-ring rounded-full border border-white/30" style={{ animationDelay: '0.9s' }} />
          <span
            className="absolute -inset-10 rounded-full blur-2xl"
            style={{ background: 'radial-gradient(closest-side, rgba(255,190,100,0.55), transparent)', animation: 'fade 0.9s ease both' }}
          />
          <svg viewBox="0 0 48 48" width="84" height="84" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" className="relative">
            <path d="M12 36V12l24 24V12" pathLength="1" strokeDasharray="1" strokeDashoffset="1" style={{ animation: 'draw 1s 0.15s ease forwards' }} />
            <path d="M5 24a19 19 0 0 1 4-11.6M43 24a19 19 0 0 1-4 11.6" opacity=".55" pathLength="1" strokeDasharray="1" strokeDashoffset="1" style={{ animation: 'draw 0.8s 0.7s ease forwards' }} />
          </svg>
        </div>
        <p className="text-2xl font-light tracking-[0.28em] text-white" style={{ animation: 'rise 0.7s 0.55s cubic-bezier(.2,.7,.2,1) both' }}>
          NEXUS CONNECT
        </p>
      </div>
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

export function Mark({ size = 28 }: { size?: number }) {
  return <NexusMark size={size} className="text-white" />
}
