import { ReactNode } from 'react'
<<<<<<< HEAD
import { useEffect, useRef, useState } from 'react'
=======
import { useState } from 'react'
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import { AlertTriangle, Eye, EyeOff, Loader2, X } from './icons'
import type { Broadcast, BroadcastStatus } from './types'

export const STATUSES: BroadcastStatus[] = ['pending', 'countdown', 'prepared', 'sent', 'failed', 'cancelled']

const STATUS_TONE: Record<BroadcastStatus, string> = {
  pending: 'text-candle border-candle/45',
  countdown: 'text-accent border-accent/60',
  prepared: 'text-brand-soft border-brand/50',
  sent: 'text-signal border-signal/45',
  failed: 'text-blood border-blood/45',
  cancelled: 'text-faint border-edge/30 line-through',
}

export const STATUS_LABEL: Record<BroadcastStatus, string> = {
  pending: 'Waiting',
  countdown: 'Countdown',
  prepared: 'Ready to paste',
  sent: 'Sent',
  failed: 'Failed',
  cancelled: 'Cancelled',
}

const pill = 'inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium'

export const ACTIVE_STATUSES: BroadcastStatus[] = ['pending', 'countdown', 'prepared']

export function StatusBadge({ status }: { status: BroadcastStatus }) {
<<<<<<< HEAD
  return <span className={`${pill} ${STATUS_TONE[status]}`}>
      {ACTIVE_STATUSES.includes(status) && <span className="pulse-dot h-1.5 w-1.5 rounded-full bg-current" />}
      {STATUS_LABEL[status]}
    </span>
=======
  return <span className={`${pill} ${STATUS_TONE[status]}`}>{STATUS_LABEL[status]}</span>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
}

export function deliveryNote(b: Pick<Broadcast, 'status' | 'deliveryMode'>): string | null {
  if (b.status !== 'sent') return null
  return 'Confirmed by you'
}

export function Panel({
  title,
  action,
  children,
  className = '',
<<<<<<< HEAD
  id,
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
}: {
  title?: string
  action?: ReactNode
  children: ReactNode
  className?: string
<<<<<<< HEAD
  id?: string
}) {
  return (
    <section id={id} className={`glass rise scroll-mt-6 p-4 md:p-5 ${className}`}>
=======
}) {
  return (
    <section className={`glass p-4 md:p-5 ${className}`}>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          {title && <h2 className="text-base font-semibold text-fg">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

<<<<<<< HEAD
export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />
}

export function SkeletonRows({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-3 py-2" role="status" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="slide-in flex items-center gap-3" style={{ ['--i' as string]: i }}>
          <Skeleton className="h-10 w-10 shrink-0 !rounded-full" />
          <div className="min-w-0 flex-1 space-y-2">
            <Skeleton className="h-3.5 w-3/4" />
            <Skeleton className="h-3 w-1/3" />
          </div>
          <Skeleton className="h-6 w-16 !rounded-full" />
        </div>
      ))}
    </div>
  )
}

export function useCountUp(target: number, ms = 900) {
  const [value, setValue] = useState(0)
  const from = useRef(0)
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setValue(target)
      return
    }
    const start = performance.now()
    const begin = from.current
    let raf = 0
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / ms)
      const eased = 1 - Math.pow(1 - t, 3)
      const next = Math.round(begin + (target - begin) * eased)
      from.current = next
      setValue(next)
      if (t < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, ms])
  return value
}

=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-muted" role="status">
      <Loader2 className="animate-spin text-accent" size={16} /> {label}
    </div>
  )
}

export function Empty({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
<<<<<<< HEAD
    <div className="flex flex-col items-center space-y-1 py-8 text-center">
      <svg className="float mb-3" width="84" height="84" viewBox="0 0 84 84" fill="none" aria-hidden="true">
        <circle cx="42" cy="42" r="30" stroke="currentColor" strokeOpacity="0.25" strokeWidth="2" />
        <circle cx="42" cy="42" r="19" stroke="currentColor" strokeOpacity="0.4" strokeWidth="2" strokeDasharray="4 6" />
        <circle cx="42" cy="42" r="6" className="fill-brand" />
        <circle cx="66" cy="24" r="3.5" fill="#ffc46b" />
      </svg>
=======
    <div className="space-y-1 py-6">
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      <p className="text-sm font-medium text-fg">{title}</p>
      {hint && <p className="muted max-w-md">{hint}</p>}
      {action && <div className="pt-2">{action}</div>}
    </div>
  )
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2 rounded-xl border border-blood/50 bg-blood/10 p-3 text-sm text-fg" role="alert">
      <AlertTriangle size={16} className="mt-0.5 shrink-0" /> <span>{message}</span>
    </div>
  )
}

export function Notice({ tone, children }: { tone: 'warn' | 'info'; children: ReactNode }) {
  const c = tone === 'warn' ? 'border-candle/40 bg-candle/10 text-fg' : 'border-signal/35 bg-signal/10 text-fg'
  return <div className={`rounded-xl border p-3 text-sm ${c}`}>{children}</div>
}

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
<<<<<<< HEAD
  const pressedBackdrop = useRef(false)
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/55 p-4 backdrop-blur-sm sm:items-center" style={{ animation: 'fade 0.2s ease both' }} onMouseDown={(e) => { pressedBackdrop.current = e.target === e.currentTarget }} onClick={(e) => { if (e.target === e.currentTarget && pressedBackdrop.current) onClose() }}>
      <div className="glass max-h-[90vh] w-full max-w-md overflow-y-auto p-5" style={{ background: 'var(--toast)', animation: 'rise 0.3s cubic-bezier(.2,.7,.2,1) both' }} role="dialog" aria-modal="true" aria-label={title}>
=======
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/55 p-4 backdrop-blur-sm sm:items-center" style={{ animation: 'fade 0.2s ease both' }} onClick={onClose}>
      <div className="glass max-h-[90vh] w-full max-w-md overflow-y-auto p-5" style={{ background: 'var(--toast)', animation: 'rise 0.3s cubic-bezier(.2,.7,.2,1) both' }} role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        <div className="mb-4 flex items-center justify-between">
          <h2 className="font-semibold text-fg">{title}</h2>
          <button className="text-muted hover:text-fg" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Toggle({ checked, onChange, label, hint }: { checked: boolean; onChange: (v: boolean) => void; label: string; hint?: string }) {
  return (
    <label className="flex cursor-pointer items-center justify-between gap-4 py-2">
      <span>
        <span className="block text-sm text-fg">{label}</span>
        {hint && <span className="muted">{hint}</span>}
      </span>
      <input type="checkbox" role="switch" className="peer sr-only" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className="relative h-6 w-11 shrink-0 rounded-full border border-edge/25 bg-surface/10 transition-colors duration-200 after:absolute after:left-0.5 after:top-0.5 after:h-[18px] after:w-[18px] after:rounded-full after:bg-white after:shadow after:transition-transform after:duration-200 after:content-[''] peer-checked:border-transparent peer-checked:bg-brand peer-checked:after:translate-x-5 peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-brand" />
    </label>
  )
}

export const fmt = (iso?: string | null) => (iso ? new Date(iso).toLocaleString() : '-')

export function timeAgo(iso?: string | null) {
  if (!iso) return 'never'
  const s = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000))
  if (s < 10) return 'just now'
  if (s < 60) return `${s}s ago`
  if (s < 3600) return `${Math.floor(s / 60)}m ago`
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`
  return `${Math.floor(s / 86400)}d ago`
}

export function PasswordInput({
  id,
  value,
  onChange,
  autoComplete,
  minLength,
  required = true,
  placeholder,
  invalid,
}: {
  id: string
  value: string
  onChange: (v: string) => void
  autoComplete: string
  minLength?: number
  required?: boolean
  placeholder?: string
  invalid?: boolean
}) {
  const [shown, setShown] = useState(false)
  const missing = minLength ? minLength - value.length : 0
  return (
    <div>
      <div className="relative">
        <input
          id={id}
          type={shown ? 'text' : 'password'}
          className="input !pr-11"
          autoComplete={autoComplete}
          required={required}
          placeholder={placeholder}
          value={value}
          aria-invalid={invalid || undefined}
          aria-describedby={minLength ? `${id}-count` : undefined}
          onChange={(e) => onChange(e.target.value)}
        />
        <button
          type="button"
          className="absolute right-1.5 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full text-muted transition-colors hover:bg-surface/15 hover:text-fg"
          onClick={() => setShown((v) => !v)}
          aria-label={shown ? 'Hide password' : 'Show password'}
          aria-pressed={shown}
          title={shown ? 'Hide password' : 'Show password'}
        >
          {shown ? <EyeOff size={17} /> : <Eye size={17} />}
        </button>
      </div>
      {minLength ? (
        <p id={`${id}-count`} className={`mt-1 text-xs ${value && missing <= 0 ? 'text-signal' : 'text-muted'}`} aria-live="polite">
          {!value
            ? `Use at least ${minLength} characters.`
            : missing > 0
              ? `${missing} more character${missing === 1 ? '' : 's'} needed (${value.length} of ${minLength}).`
              : 'Long enough.'}
        </p>
      ) : null}
    </div>
  )
}

export function Field({ id, label, hint, error, children }: { id: string; label: string; hint?: ReactNode; error?: string | null; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-fg">
        {label}
      </label>
      {children}
      {error ? (
        <p className="mt-1 text-xs text-blood" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="mt-1 text-xs text-muted">{hint}</p>
      ) : null}
    </div>
  )
}

export function Avatar({ user, size = 32 }: { user: { username: string; displayName?: string | null; avatar?: string | null } | null; size?: number }) {
  const name = user?.displayName || user?.username || '?'
  if (user?.avatar) {
    return <img src={user.avatar} alt="" width={size} height={size} className="shrink-0 rounded-full object-cover" style={{ width: size, height: size }} />
  }
  return (
    <span
      className="flex shrink-0 items-center justify-center rounded-full font-medium text-white"
      style={{ width: size, height: size, fontSize: size * 0.42, background: 'linear-gradient(145deg, #a305f5, #5a00a3)' }}
      aria-hidden="true"
    >
      {name.slice(0, 1).toUpperCase()}
    </span>
  )
}
