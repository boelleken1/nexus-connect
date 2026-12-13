import { useEffect, useState } from 'react'
import { api } from './api'
import { Check, Loader2, XCircle } from './icons'
import { Field } from './ui'
import { USERNAME_RULE, USERNAME_RE } from './validate'

type State = { kind: 'idle' } | { kind: 'checking' } | { kind: 'free' } | { kind: 'taken' } | { kind: 'invalid'; reason: string }

export function UsernameField({ id, value, onChange, placeholder = 'e.g. alex_roblox' }: { id: string; value: string; onChange: (v: string) => void; placeholder?: string }) {
  const [state, setState] = useState<State>({ kind: 'idle' })

  useEffect(() => {
    const name = value.trim()
    if (!name) {
      setState({ kind: 'idle' })
      return
    }
    if (!USERNAME_RE.test(name)) {
      setState({ kind: 'invalid', reason: USERNAME_RULE })
      return
    }
    setState({ kind: 'checking' })
    let alive = true
    const timer = window.setTimeout(() => {
      api
        .get<{ valid: boolean; available: boolean; reason: string | null }>(`/api/auth/username-available?username=${encodeURIComponent(name)}`)
        .then((r) => {
          if (!alive) return
          if (!r.valid) setState({ kind: 'invalid', reason: r.reason ?? USERNAME_RULE })
          else setState({ kind: r.available ? 'free' : 'taken' })
        })
        .catch(() => alive && setState({ kind: 'idle' }))
    }, 350)
    return () => {
      alive = false
      window.clearTimeout(timer)
    }
  }, [value])

  const bad = state.kind === 'taken' || state.kind === 'invalid'
  return (
    <Field id={id} label="Username" hint={state.kind === 'idle' ? USERNAME_RULE : undefined}>
      <div className="relative">
        <input
          id={id}
          className="input !pr-10"
          autoComplete="username"
          placeholder={placeholder}
          maxLength={32}
          value={value}
          aria-invalid={bad || undefined}
          onChange={(e) => onChange(e.target.value)}
        />
        <span className="absolute right-3 top-1/2 -translate-y-1/2" aria-hidden="true">
          {state.kind === 'checking' && <Loader2 size={16} className="animate-spin text-muted" />}
          {state.kind === 'free' && <Check size={16} className="text-signal" />}
          {bad && <XCircle size={16} className="text-blood" />}
        </span>
      </div>
      <p className={`mt-1 min-h-[1rem] text-xs ${state.kind === 'free' ? 'text-signal' : bad ? 'text-blood' : 'text-muted'}`} aria-live="polite">
        {state.kind === 'checking' && 'Checking if this username is free'}
        {state.kind === 'free' && 'Username is free'}
        {state.kind === 'taken' && 'Username is already taken'}
        {state.kind === 'invalid' && state.reason}
      </p>
    </Field>
  )
}

