import { useEffect, useState } from 'react'
import { Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { DISCORD_PURPOSE_KEY } from '../lib/sso'
import type { User } from '../lib/types'
import { Discord, Loader2 } from '../lib/icons'

const inflight = new Map<string, Promise<'login' | 'link'>>()

export default function DiscordCallback() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { discordLogin, setUser } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const code = params.get('code')
  const state = params.get('state')
  const denied = params.get('error')

  useEffect(() => {
    if (!code || !state) return
    let alive = true
    let purpose: 'login' | 'link' = 'login'
    try {
      purpose = sessionStorage.getItem(DISCORD_PURPOSE_KEY) === 'link' ? 'link' : 'login'
      sessionStorage.removeItem(DISCORD_PURPOSE_KEY)
    } catch {
      purpose = 'login'
    }
    let run = inflight.get(state)
    if (!run) {
      run = (async () => {
        if (purpose === 'link') {
          setUser(await api.post<User>('/api/auth/discord/link', { code, state }))
        } else {
          await discordLogin(code, state)
        }
        return purpose
      })()
      inflight.set(state, run)
    }
    run
      .then((p) => alive && navigate(p === 'link' ? '/settings' : '/', { replace: true }))
      .catch((e) => alive && setError(errText(e)))
    return () => {
      alive = false
    }
  }, [code, state, discordLogin, navigate, setUser])

  if (!code || !state) {
    if (!denied) return <Navigate to="/login" replace />
  }

  const message = denied ? 'Discord sign-in was cancelled.' : error

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center p-4">
      <div className="glass w-full max-w-sm space-y-4 p-8 text-center" style={{ animation: 'rise 0.5s cubic-bezier(.2,.7,.2,1) both' }}>
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border border-white/30 bg-white/15 text-white">
          {message ? <Discord size={26} /> : <Loader2 size={26} className="animate-spin" />}
        </div>
        <h1 className="!text-2xl">{message ? 'Could not sign you in' : 'Signing you in'}</h1>
        <p className="muted">{message ?? 'Checking your Discord account.'}</p>
        {message && (
          <button className="btn-primary" onClick={() => navigate('/login', { replace: true })}>
            Back to sign in
          </button>
        )}
      </div>
    </div>
  )
}
