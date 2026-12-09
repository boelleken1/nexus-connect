import { FormEvent, useEffect, useRef, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Discord, Google, Loader2, Mail, Microsoft } from '../lib/icons'
import { Mark } from '../components/Effects'
import { useAuth } from '../lib/auth'
import { ApiError, api, errText, friendly } from '../lib/api'
import { mountGoogle, oauthRedirect } from '../lib/sso'
import type { AuthProviders, User } from '../lib/types'
import { ErrorBox, Notice, PasswordInput } from '../lib/ui'

type Busy = 'form' | 'google' | 'microsoft' | 'discord' | null
type Mode = 'signin' | 'register' | 'verify'

const NO_PROVIDERS: AuthProviders = { google: null, microsoft: null, discord: null, signup: false, emailSignup: false, appOnly: true, inApp: true }

export default function Login() {
  const { user, login, ssoLogin, adopt } = useAuth()
  const [providers, setProviders] = useState<AuthProviders | null>(null)
  const [mode, setMode] = useState<Mode>('signin')
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [info, setInfo] = useState<string | null>(null)
  const [busy, setBusy] = useState<Busy>(null)
  const [error, setError] = useState<string | null>(null)
  const [googleKey, setGoogleKey] = useState(0)
  const [leaving, setLeaving] = useState(false)
  const [finished, setFinished] = useState(false)
  const signedHere = useRef(false)
  const googleEl = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.get<AuthProviders>('/api/auth/providers').then(setProviders).catch(() => setProviders(NO_PROVIDERS))
  }, [])

  const googleId = providers?.google?.clientId

  const finish = () => {
    setLeaving(true)
    window.setTimeout(() => setFinished(true), 650)
  }

  const withSignIn = async (kind: Busy, run: () => Promise<void>) => {
    setBusy(kind)
    setError(null)
    signedHere.current = true
    try {
      await run()
      finish()
    } catch (err) {
      signedHere.current = false
      if (err instanceof ApiError && errText(err) === 'email_not_verified') {
        if (identifier.includes('@')) setEmail(identifier.trim())
        setMode('verify')
        setInfo('Enter the 6-digit code we emailed you.')
      } else {
        setError(friendly(err))
      }
      if (kind === 'google') setGoogleKey((k) => k + 1)
    } finally {
      setBusy(null)
    }
  }

  useEffect(() => {
    const el = googleEl.current
    if (!googleId || !el || mode === 'verify') return
    let alive = true
    mountGoogle(el, googleId, (idToken, nonce) => {
      void withSignIn('google', () => ssoLogin('google', idToken, nonce))
    }).catch((e) => alive && setError(friendly(e)))
    return () => {
      alive = false
    }
  }, [googleId, googleKey, ssoLogin, mode])

  if (user && (finished || !signedHere.current)) return <Navigate to="/" replace />

  const go = (next: Mode) => {
    setMode(next)
    setError(null)
    setInfo(null)
  }

  const signIn = (e: FormEvent) => {
    e.preventDefault()
    void withSignIn('form', () => login(identifier.trim(), password))
  }

  const register = async (e: FormEvent) => {
    e.preventDefault()
    setBusy('form')
    setError(null)
    try {
      await api.post('/api/auth/register', { username: username.trim(), email: email.trim(), password })
      setCode('')
      setMode('verify')
      setInfo(`We sent a 6-digit code to ${email.trim()}. It is valid for 15 minutes.`)
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  const verify = (e: FormEvent) => {
    e.preventDefault()
    void withSignIn('form', async () => {
      const res = await api.post<{ accessToken: string; user: User }>('/api/auth/verify-email', { email: email.trim(), code: code.trim() })
      adopt(res.accessToken, res.user)
    })
  }

  const resend = async () => {
    setError(null)
    try {
      await api.post('/api/auth/resend-code', { email: email.trim() })
      setInfo('If that email has a pending account, a new code is on its way.')
    } catch (err) {
      setError(friendly(err))
    }
  }

  const oauth = async (provider: 'microsoft' | 'discord') => {
    setBusy(provider)
    setError(null)
    try {
      await oauthRedirect(provider, 'login')
    } catch (err) {
      setError(friendly(err))
      setBusy(null)
    }
  }

  const rise = (i: number) => ({ '--i': i + 2 }) as React.CSSProperties
  const noteBrowser = providers && providers.appOnly && !providers.inApp

  const provButton = (key: 'microsoft' | 'discord', label: string, icon: JSX.Element, i: number) => (
    <button
      type="button"
      className="btn rise w-full !py-2.5"
      style={rise(i)}
      disabled={!providers?.[key] || busy !== null}
      title={providers?.[key] ? undefined : `${label} sign-in is not set up on this server`}
      onClick={() => void oauth(key)}
    >
      {busy === key ? <Loader2 size={16} className="animate-spin" /> : icon} Continue with {label}
      {providers && !providers[key] && <span className="text-xs text-zinc-400">not set up</span>}
    </button>
  )

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center overflow-hidden px-4 py-10">
      <div className="grid w-full max-w-5xl items-center gap-10 lg:grid-cols-[1fr_26rem]">
        <div className="hidden lg:block" style={{ animation: 'rise 0.8s cubic-bezier(.2,.7,.2,1) both' }}>
          <p className="mb-4 text-xs tracking-[0.3em] text-zinc-300">EMERGENCY HAMBURG</p>
          <h1 className="!text-6xl !leading-[1.04]">
            Welcome
            <br />
            to Nexus
            <br />
            Connect
          </h1>
          <p className="mt-6 max-w-sm text-base leading-relaxed text-zinc-300">Pick a broadcast, press Run, and your desktop agent gets it into the game.</p>
        </div>

        <div
          className="glass relative min-w-0 space-y-5 p-7"
          style={{ animation: leaving ? 'leave 0.55s cubic-bezier(.5,0,.8,.4) forwards' : 'rise 0.7s 0.1s cubic-bezier(.2,.7,.2,1) both' }}
        >
          {leaving && (
            <div className="absolute inset-0 z-10 flex items-center justify-center rounded-2xl bg-[#35219f]/85" style={{ animation: 'fade 0.25s ease both' }}>
              <span className="flex h-16 w-16 items-center justify-center rounded-full bg-white text-[#2b1a78]">
                <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="m5 12.5 4.5 4.5L19 7.5" pathLength="1" strokeDasharray="1" strokeDashoffset="1" style={{ animation: 'draw 0.4s 0.1s ease forwards' }} />
                </svg>
              </span>
            </div>
          )}

          <div className="rise flex items-center gap-3" style={rise(0)}>
            <span className="relative flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-white/30 bg-white/15">
              <span className="absolute inset-0 animate-ring rounded-full border border-white/40" />
              <Mark size={26} />
            </span>
            <div className="min-w-0">
              <h2 className="text-xl font-normal text-white">{mode === 'signin' ? 'Sign in' : mode === 'register' ? 'Create account' : 'Confirm your email'}</h2>
              <p className="muted">{mode === 'verify' ? 'One last step' : 'Email, Google, Microsoft or Discord'}</p>
            </div>
          </div>

          {noteBrowser && mode === 'signin' && (
            <Notice tone="warn">This is a browser. Only the owner can sign in here. Everyone else needs the Nexus Connect desktop app.</Notice>
          )}
          {error && <ErrorBox message={error} />}
          {info && !error && <Notice tone="info">{info}</Notice>}

          {mode !== 'verify' && (
            <>
              <div className="space-y-2.5">
                <div className="rise" style={rise(1)}>
                  {providers?.google ? (
                    <div className="flex min-h-[44px] justify-center overflow-hidden rounded-full" aria-busy={busy === 'google'}>
                      <div ref={googleEl} className="w-full max-w-[400px]" />
                    </div>
                  ) : (
                    <button type="button" className="btn w-full !py-2.5" disabled title="Google sign-in is not set up on this server">
                      <Google size={16} /> Continue with Google
                      {providers && <span className="text-xs text-zinc-400">not set up</span>}
                    </button>
                  )}
                </div>
                {provButton('microsoft', 'Microsoft', <Microsoft size={16} />, 2)}
                {provButton('discord', 'Discord', <Discord size={16} />, 3)}
              </div>

              <div className="rise flex items-center gap-3 text-xs text-zinc-400" style={rise(4)}>
                <span className="h-px flex-1 bg-white/20" />
                or use your email
                <span className="h-px flex-1 bg-white/20" />
              </div>
            </>
          )}

          {mode === 'signin' && (
            <form onSubmit={signIn} className="space-y-4">
              <div className="rise" style={rise(5)}>
                <label htmlFor="u" className="mb-1.5 block text-sm text-zinc-300">Email or username</label>
                <input id="u" className="input" autoComplete="username" value={identifier} onChange={(e) => setIdentifier(e.target.value)} required maxLength={254} />
              </div>
              <div className="rise" style={rise(6)}>
                <label htmlFor="p" className="mb-1.5 block text-sm text-zinc-300">Password</label>
                <PasswordInput id="p" autoComplete="current-password" value={password} onChange={setPassword} />
              </div>
              <button className="btn-primary rise w-full !py-3" style={rise(7)} disabled={busy !== null}>
                {busy === 'form' ? <Loader2 size={16} className="animate-spin" /> : <Mail size={16} />} Sign in
              </button>
            </form>
          )}

          {mode === 'register' && (
            <form onSubmit={register} className="space-y-4">
              <div>
                <label htmlFor="ru" className="mb-1.5 block text-sm text-zinc-300">Username</label>
                <input id="ru" className="input" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} pattern="[A-Za-z0-9_.\-]{3,32}" title="3 to 32 letters, numbers, dots, dashes or underscores" required />
              </div>
              <div>
                <label htmlFor="re" className="mb-1.5 block text-sm text-zinc-300">Email</label>
                <input id="re" type="email" className="input" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={254} />
              </div>
              <div>
                <label htmlFor="rp" className="mb-1.5 block text-sm text-zinc-300">Password</label>
                <PasswordInput id="rp" autoComplete="new-password" minLength={12} value={password} onChange={setPassword} />
                <p className="muted mt-1 text-xs">At least 12 characters.</p>
              </div>
              <button className="btn-primary w-full !py-3" disabled={busy !== null}>
                {busy === 'form' ? <Loader2 size={16} className="animate-spin" /> : <Mail size={16} />} Send my code
              </button>
            </form>
          )}

          {mode === 'verify' && (
            <form onSubmit={verify} className="space-y-4">
              <div>
                <label htmlFor="ve" className="mb-1.5 block text-sm text-zinc-300">Email</label>
                <input id="ve" type="email" className="input" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={254} />
              </div>
              <div>
                <label htmlFor="vc" className="mb-1.5 block text-sm text-zinc-300">6-digit code</label>
                <input id="vc" className="input text-center font-mono text-xl tracking-[0.4em]" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} required />
              </div>
              <button className="btn-primary w-full !py-3" disabled={busy !== null || code.length !== 6}>
                {busy === 'form' ? <Loader2 size={16} className="animate-spin" /> : null} Confirm and sign in
              </button>
              <button type="button" className="btn w-full" onClick={() => void resend()}>Send a new code</button>
            </form>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            {mode === 'signin' ? (
              providers?.emailSignup ? (
                <button type="button" className="text-zinc-200 underline-offset-4 hover:underline" onClick={() => go('register')}>New here? Create an account</button>
              ) : (
                <span className="muted text-xs">Accounts are created by the owner.</span>
              )
            ) : (
              <button type="button" className="text-zinc-200 underline-offset-4 hover:underline" onClick={() => go('signin')}>Back to sign in</button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
