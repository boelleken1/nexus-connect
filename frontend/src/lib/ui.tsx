import { ReactNode } from 'react'
import { useState } from 'react'
import { AlertTriangle, Eye, EyeOff, Loader2, X } from './icons'
import type { Broadcast, BroadcastStatus } from './types'

export const STATUSES: BroadcastStatus[] = ['pending', 'countdown', 'prepared', 'sent', 'failed', 'cancelled']

const STATUS_TONE: Record<BroadcastStatus, string> = {
  pending: 'text-candle border-candle/45',
  countdown: 'text-accent-soft border-accent/60',
  prepared: 'text-wisp border-wisp/50',
  sent: 'text-signal border-signal/45',
  failed: 'text-blood border-blood/45',
  cancelled: 'text-zinc-500 border-line line-through decoration-zinc-600',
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
  return <span className={`${pill} ${STATUS_TONE[status]}`}>{STATUS_LABEL[status]}</span>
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
}: {
  title?: string
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`glass p-4 md:p-5 ${className}`}>
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          {title && <h2 className="text-base font-semibold text-zinc-100">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-zinc-400" role="status">
      <Loader2 className="animate-spin text-accent" size={16} /> {label}
    </div>
  )
}

export function Empty({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="space-y-1 py-6">
      <p className="text-sm font-medium text-zinc-200">{title}</p>
      {hint && <p className="muted max-w-md">{hint}</p>}
      {action && <div className="pt-2">{action}</div>}
    </div>
  )
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2 rounded-xl border border-blood/50 bg-blood/10 p-3 text-sm text-red-100" role="alert">
      <AlertTriangle size={16} className="mt-0.5 shrink-0" /> <span>{message}</span>
    </div>
  )
}

export function Notice({ tone, children }: { tone: 'warn' | 'info'; children: ReactNode }) {
  const c = tone === 'warn' ? 'border-candle/35 bg-candle/10 text-yellow-50' : 'border-signal/30 bg-signal/10 text-emerald-50'
  return <div className={`rounded-xl border p-3 text-sm ${c}`}>{children}</div>
}

export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-[#1a0f55]/70 p-4 backdrop-blur-sm sm:items-center" style={{ animation: 'fade 0.2s ease both' }} onClick={onClose}>
      <div className="glass max-h-[90vh] w-full max-w-md overflow-y-auto !bg-[#3a2793] p-5" style={{ animation: 'rise 0.3s cubic-bezier(.2,.7,.2,1) both' }} role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="font-semibold text-zinc-100">{title}</h2>
          <button className="text-zinc-400 hover:text-white" onClick={onClose} aria-label="Close">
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
        <span className="block text-sm text-zinc-100">{label}</span>
        {hint && <span className="muted">{hint}</span>}
      </span>
      <input type="checkbox" role="switch" className="peer sr-only" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className="relative h-6 w-11 shrink-0 rounded-full border border-white/25 bg-white/10 transition-colors duration-200 after:absolute after:left-0.5 after:top-0.5 after:h-[18px] after:w-[18px] after:rounded-full after:bg-white after:transition-transform after:duration-200 after:content-[''] peer-checked:bg-[#efe6ff] peer-checked:after:translate-x-5 peer-checked:after:bg-[#2b1a78] peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-white" />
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
}: {
  id: string
  value: string
  onChange: (v: string) => void
  autoComplete: string
  minLength?: number
  required?: boolean
  placeholder?: string
}) {
  const [shown, setShown] = useState(false)
  return (
    <div className="relative">
      <input
        id={id}
        type={shown ? 'text' : 'password'}
        className="input !pr-11"
        autoComplete={autoComplete}
        minLength={minLength}
        required={required}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <button
        type="button"
        className="absolute right-1.5 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full text-zinc-300 transition-colors hover:bg-white/15 hover:text-white"
        onClick={() => setShown((v) => !v)}
        aria-label={shown ? 'Hide password' : 'Show password'}
        aria-pressed={shown}
        title={shown ? 'Hide password' : 'Show password'}
      >
        {shown ? <EyeOff size={17} /> : <Eye size={17} />}
      </button>
    </div>
  )
}
