import { FormEvent, useEffect, useRef, useState } from 'react'
import { Navigate } from 'react-router-dom'
<<<<<<< HEAD
import { Discord, Loader2 } from '../lib/icons'
=======
import { Discord, Google, Loader2 } from '../lib/icons'
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import { Mark } from '../components/Effects'
import { useAuth } from '../lib/auth'
import { api, friendly } from '../lib/api'
import { OAuthProvider, oauthRedirect } from '../lib/sso'
import type { AuthProviders } from '../lib/types'
import { ErrorBox, Field, Notice, PasswordInput } from '../lib/ui'

type Busy = 'form' | OAuthProvider | null

const NO_PROVIDERS: AuthProviders = { google: null, discord: null, signup: false, appOnly: true, inApp: true }

export default function Login() {
  const { user, login } = useAuth()
  const [providers, setProviders] = useState<AuthProviders | null>(null)
  const [usePassword, setUsePassword] = useState(false)
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState<Busy>(null)
  const [error, setError] = useState<string | null>(null)
  const [problems, setProblems] = useState<Record<string, string | null>>({})
  const [leaving, setLeaving] = useState(false)
  const [finished, setFinished] = useState(false)
  const signedHere = useRef(false)

  useEffect(() => {
    api.get<AuthProviders>('/api/auth/providers').then(setProviders).catch(() => setProviders(NO_PROVIDERS))
  }, [])

  if (user && (finished || !signedHere.current)) return <Navigate to="/" replace />

  const signIn = async (e: FormEvent) => {
    e.preventDefault()
    const found = { identifier: identifier.trim() ? null : 'Enter your username.', password: password ? null : 'Enter your password.' }
    setProblems(found)
    if (found.identifier || found.password) return
    setBusy('form')
    setError(null)
    signedHere.current = true
    try {
      await login(identifier.trim(), password)
      setLeaving(true)
      window.setTimeout(() => setFinished(true), 650)
    } catch (err) {
      signedHere.current = false
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  const oauth = async (provider: OAuthProvider) => {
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
<<<<<<< HEAD
  const nothingSetUp = providers && !providers.discord
=======
  const nothingSetUp = providers && !providers.google && !providers.discord
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

  const provButton = (key: OAuthProvider, label: string, icon: JSX.Element, i: number) => (
    <button
      type="button"
      className="btn rise w-full !py-2.5"
      style={rise(i)}
      disabled={!providers?.[key] || busy !== null}
      title={providers?.[key] ? undefined : `${label} sign-in is not set up yet. The owner adds it in Settings.`}
      onClick={() => void oauth(key)}
    >
      {busy === key ? <Loader2 size={16} className="animate-spin" /> : icon} Continue with {label}
      {providers && !providers[key] && <span className="text-xs text-muted">not set up</span>}
    </button>
  )

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center overflow-x-hidden px-4 py-8">
<<<<<<< HEAD
      <video className="media-art pointer-events-none fixed inset-0 -z-10 h-full w-full object-cover opacity-80" src="/media/login.mp4" autoPlay muted loop playsInline aria-hidden="true" />
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      <div className="grid w-full max-w-5xl items-center gap-6 lg:grid-cols-[1fr_26rem] lg:gap-10">
        <div className="min-w-0 text-center lg:text-left" style={{ animation: 'rise 0.8s cubic-bezier(.2,.7,.2,1) both' }}>
          <p className="mb-2 text-xs tracking-[0.3em] text-muted lg:mb-4">EMERGENCY HAMBURG</p>
          <h1 className="!text-4xl !leading-[1.06] sm:!text-5xl lg:!text-6xl">
            Welcome to <span className="whitespace-nowrap">Nexus Connect</span>
          </h1>
          <p className="mx-auto mt-3 max-w-sm text-sm leading-relaxed text-muted sm:text-base lg:mx-0 lg:mt-6">Pick a broadcast, press Run, and your desktop agent gets it into the game.</p>
        </div>

        <div
          className="glass relative min-w-0 space-y-5 p-5 sm:p-7"
<<<<<<< HEAD
          style={{ animation: leaving ? 'leave 0.55s cubic-bezier(.5,0,.8,.4) forwards' : 'rise 0.7s 0.1s cubic-bezier(.2,.7,.2,1) both', boxShadow: '0 0 90px -24px rgb(var(--brand) / 0.55)' }}
=======
          style={{ animation: leaving ? 'leave 0.55s cubic-bezier(.5,0,.8,.4) forwards' : 'rise 0.7s 0.1s cubic-bezier(.2,.7,.2,1) both' }}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        >
          {leaving && (
            <div className="absolute inset-0 z-10 flex items-center justify-center rounded-2xl" style={{ background: 'var(--toast)', animation: 'fade 0.25s ease both' }}>
              <span className="flex h-16 w-16 items-center justify-center rounded-full bg-brand text-white">
                <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="m5 12.5 4.5 4.5L19 7.5" pathLength="1" strokeDasharray="1" strokeDashoffset="1" style={{ animation: 'draw 0.4s 0.1s ease forwards' }} />
                </svg>
              </span>
            </div>
          )}

          <div className="rise flex items-center gap-3" style={rise(0)}>
            <Mark size={44} />
            <div className="min-w-0">
              <h2 className="text-xl font-normal text-fg">Sign in</h2>
<<<<<<< HEAD
              <p className="muted">{usePassword ? 'Owner account' : 'With your Discord account'}</p>
            </div>
          </div>

          {noteBrowser && <Notice tone="warn">In a browser only the owner can sign in. Everyone else uses the desktop app.</Notice>}
          {nothingSetUp && !usePassword && !noteBrowser && <Notice tone="info">Discord sign-in is not set up yet. The owner can sign in with the password below and add them in Settings.</Notice>}
=======
              <p className="muted">{usePassword ? 'Owner account' : 'Google or Discord'}</p>
            </div>
          </div>

          {noteBrowser && <Notice tone="warn">This is a browser. Only the owner can sign in here. Everyone else needs the Nexus Connect desktop app or the installed phone app.</Notice>}
          {nothingSetUp && !usePassword && <Notice tone="info">Google and Discord are not set up yet. The owner can sign in with the password below and add them in Settings.</Notice>}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
          {error && <ErrorBox message={error} />}

          {!usePassword ? (
            <div className="space-y-2.5">
<<<<<<< HEAD
              {provButton('discord', 'Discord', <Discord size={16} />, 1)}
              <p className="muted pt-1 text-center text-xs">Sign in with Discord. You can connect Google later in Settings. No email is used. If sign-up is closed, ask the owner to invite your Discord username.</p>
=======
              {provButton('google', 'Google', <Google size={16} />, 1)}
              {provButton('discord', 'Discord', <Discord size={16} />, 2)}
              <p className="muted pt-1 text-center text-xs">New here? Sign in with Google or Discord. If sign-up is closed, ask the owner to invite the email of that account.</p>
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            </div>
          ) : (
            <form onSubmit={signIn} noValidate className="space-y-4">
              <Field id="u" label="Username" hint="The username you chose when you set up the owner account." error={problems.identifier}>
                <input id="u" className="input" autoComplete="username" placeholder="e.g. server_owner" value={identifier} onChange={(e) => setIdentifier(e.target.value)} maxLength={254} aria-invalid={problems.identifier ? true : undefined} />
              </Field>
              <Field id="p" label="Password" error={problems.password}>
                <PasswordInput id="p" autoComplete="current-password" required={false} placeholder="Your password" value={password} onChange={setPassword} invalid={Boolean(problems.password)} />
              </Field>
              <button className="btn-primary w-full !py-3" disabled={busy !== null}>
                {busy === 'form' && <Loader2 size={16} className="animate-spin" />} Sign in
              </button>
            </form>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <button type="button" className="text-fg underline-offset-4 hover:underline" onClick={() => { setUsePassword((v) => !v); setError(null); setProblems({}) }}>
<<<<<<< HEAD
              {usePassword ? 'Back to Discord sign-in' : 'Owner? Sign in with a password'}
=======
              {usePassword ? 'Back to Google and Discord' : 'Owner? Sign in with a password'}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
