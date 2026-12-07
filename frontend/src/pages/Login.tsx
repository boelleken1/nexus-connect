import { FormEvent, useEffect, useRef, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Apple, Discord, Google, Loader2, Mail } from '../lib/icons'
import { Mark } from '../components/Effects'
import { useAuth } from '../lib/auth'
import { api, errText } from '../lib/api'
import { appleSignIn, discordRedirect, mountGoogle } from '../lib/sso'
import type { AuthProviders } from '../lib/types'
import { ErrorBox } from '../lib/ui'

type Busy = 'form' | 'google' | 'apple' | 'discord' | null

export default function Login() {
  const { user, login, ssoLogin } = useAuth()
  const [providers, setProviders] = useState<AuthProviders | null>(null)
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState<Busy>(null)
  const [error, setError] = useState<string | null>(null)
  const [googleKey, setGoogleKey] = useState(0)
  const [leaving, setLeaving] = useState(false)
  const [finished, setFinished] = useState(false)
  const signedHere = useRef(false)
  const googleEl = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.get<AuthProviders>('/api/auth/providers').then(setProviders).catch(() => setProviders({ email: true, google: null, apple: null, discord: null, signup: false }))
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
      setError(errText(err))
      if (kind === 'google') setGoogleKey((k) => k + 1)
    } finally {
      setBusy(null)
    }
  }

  useEffect(() => {
    const el = googleEl.current
    if (!googleId || !el) return
    let alive = true
    mountGoogle(el, googleId, (idToken, nonce) => {
      void withSignIn('google', () => ssoLogin('google', idToken, nonce))
    }).catch((e) => alive && setError(errText(e)))
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [googleId, googleKey, ssoLogin])

  if (user && (finished || !signedHere.current)) return <Navigate to="/" replace />

  const submit = (e: FormEvent) => {
    e.preventDefault()
    void withSignIn('form', () => login(identifier.trim(), password))
  }

  const apple = () => {
    if (!providers?.apple) return
    const cfg = providers.apple
    void withSignIn('apple', async () => {
      const { idToken, nonce } = await appleSignIn(cfg.clientId, cfg.redirectUri)
      await ssoLogin('apple', idToken, nonce)
    })
  }

  const discord = async () => {
    setBusy('discord')
    setError(null)
    try {
      await discordRedirect('login')
    } catch (err) {
      setError(errText(err))
      setBusy(null)
    }
  }

  const rise = (i: number) => ({ '--i': i + 2 }) as React.CSSProperties

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center overflow-hidden px-4 py-10">
      <div className="grid w-full max-w-5xl items-center gap-10 lg:grid-cols-[1fr_26rem]">
        <div className="hidden lg:block" style={{ animation: 'rise 0.8s cubic-bezier(.2,.7,.2,1) both' }}>
          <p className="mb-4 text-xs tracking-[0.3em] text-zinc-300">EMERGENCY HAMBURG</p>
          <h1 className="!text-6xl !leading-[1.04]">
            Welcome
            <br />
            back to
            <br />
            Nexus Connect
          </h1>
          <p className="mt-6 max-w-sm text-base leading-relaxed text-zinc-300">Broadcast control for your private servers. Sign in to pick up where you left off.</p>
        </div>

        <div
          className="glass relative space-y-5 p-7"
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
            <span className="relative flex h-12 w-12 items-center justify-center rounded-full border border-white/30 bg-white/15">
              <span className="absolute inset-0 animate-ring rounded-full border border-white/40" />
              <Mark size={26} />
            </span>
            <div>
              <h2 className="text-xl font-normal text-white">Sign in</h2>
              <p className="muted">Use email, Google, Apple or Discord</p>
            </div>
          </div>

          {error && <ErrorBox message={error} />}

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
            <button
              type="button"
              className="btn rise w-full !py-2.5"
              style={rise(2)}
              disabled={!providers?.apple || busy !== null}
              title={providers?.apple ? undefined : 'Apple sign-in is not set up on this server'}
              onClick={apple}
            >
              {busy === 'apple' ? <Loader2 size={16} className="animate-spin" /> : <Apple size={16} />} Continue with Apple
              {providers && !providers.apple && <span className="text-xs text-zinc-400">not set up</span>}
            </button>
            <button
              type="button"
              className="btn rise w-full !py-2.5"
              style={rise(3)}
              disabled={!providers?.discord || busy !== null}
              title={providers?.discord ? undefined : 'Discord sign-in is not set up on this server'}
              onClick={() => void discord()}
            >
              {busy === 'discord' ? <Loader2 size={16} className="animate-spin" /> : <Discord size={16} />} Continue with Discord
              {providers && !providers.discord && <span className="text-xs text-zinc-400">not set up</span>}
            </button>
          </div>

          <div className="rise flex items-center gap-3 text-xs text-zinc-400" style={rise(4)}>
            <span className="h-px flex-1 bg-white/20" />
            or use your email
            <span className="h-px flex-1 bg-white/20" />
          </div>

          <form onSubmit={submit} className="space-y-4">
            <div className="rise" style={rise(5)}>
              <label htmlFor="u" className="mb-1.5 block text-sm text-zinc-300">Email or username</label>
              <input id="u" className="input" autoComplete="username" inputMode="email" value={identifier} onChange={(e) => setIdentifier(e.target.value)} required maxLength={254} />
            </div>
            <div className="rise" style={rise(6)}>
              <label htmlFor="p" className="mb-1.5 block text-sm text-zinc-300">Password</label>
              <input id="p" type="password" className="input" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </div>
            <button className="btn-primary rise w-full !py-3" style={rise(7)} disabled={busy !== null}>
              {busy === 'form' ? <Loader2 size={16} className="animate-spin" /> : <Mail size={16} />} Sign in with email
            </button>
          </form>
          <p className="muted rise text-xs" style={rise(8)}>
            {providers?.signup
              ? 'First time with Google, Apple or Discord? A viewer account is created for you; an admin grants server access.'
              : 'Accounts are created by an admin. Social sign-in works once your email is on your account.'}
          </p>
        </div>
      </div>
    </div>
  )
}
