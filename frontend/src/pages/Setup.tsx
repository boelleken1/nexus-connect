import { FormEvent, useState } from 'react'
import { Loader2 } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { User } from '../lib/types'
import { ErrorBox } from '../lib/ui'
import { Mark } from '../components/Effects'

export default function Setup({ onDone }: { onDone: () => void }) {
  const { adopt } = useAuth()
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (password !== confirm) {
      setError('The two passwords do not match')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const res = await api.post<{ accessToken: string; user: User }>('/api/setup', {
        username: username.trim(),
        password,
        ...(email.trim() ? { email: email.trim() } : {}),
      })
      adopt(res.accessToken, res.user)
      onDone()
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="relative w-full max-w-[440px]">
        <form onSubmit={submit} className="glass space-y-4 p-7" style={{ animation: 'rise 0.7s cubic-bezier(.2,.7,.2,1) both' }}>
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-white/30 bg-white/15"><Mark size={26} /></span>
            <div>
              <h1 className="!text-2xl">Welcome to Nexus Connect</h1>
              <p className="muted">Create the owner account. You can add Google or Apple sign-in later in Settings.</p>
            </div>
          </div>
          {error && <ErrorBox message={error} />}
          <div>
            <label htmlFor="su" className="mb-1 block text-sm text-zinc-300">Username</label>
            <input id="su" className="input" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} pattern="[A-Za-z0-9_.\-]{3,32}" required />
          </div>
          <div>
            <label htmlFor="se" className="mb-1 block text-sm text-zinc-300">Email (optional, for Google or Apple sign-in)</label>
            <input id="se" type="email" className="input" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} />
          </div>
          <div>
            <label htmlFor="sp" className="mb-1 block text-sm text-zinc-300">Password</label>
            <input id="sp" type="password" className="input" autoComplete="new-password" minLength={12} value={password} onChange={(e) => setPassword(e.target.value)} required />
            <p className="muted mt-1 text-xs">At least 12 characters.</p>
          </div>
          <div>
            <label htmlFor="sc" className="mb-1 block text-sm text-zinc-300">Repeat password</label>
            <input id="sc" type="password" className="input" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
          </div>
          <button className="btn-primary w-full" disabled={busy}>
            {busy && <Loader2 size={16} className="animate-spin" />} Create owner account
          </button>
        </form>
      </div>
    </div>
  )
}
