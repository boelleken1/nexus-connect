import { useEffect, useState } from 'react'
import { Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, friendly } from '../lib/api'
import { useAuth } from '../lib/auth'
import { OAUTH_PURPOSE_KEY } from '../lib/sso'
import type { User } from '../lib/types'
import { Discord, Loader2, Microsoft } from '../lib/icons'

const inflight = new Map<string, Promise<'login' | 'link'>>()

export default function OAuthCallback() {
  const { provider } = useParams()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const { oauthLogin, setUser } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const code = params.get('code')
  const state = params.get('state')
  const denied = params.get('error')
  const valid = provider === 'discord' || provider === 'microsoft'
  const label = provider === 'microsoft' ? 'Microsoft' : 'Discord'

  useEffect(() => {
    if (!valid || !code || !state) return
    let alive = true
    let purpose: 'login' | 'link' = 'login'
    try {
      purpose = sessionStorage.getItem(OAUTH_PURPOSE_KEY) === 'link' ? 'link' : 'login'
      sessionStorage.removeItem(OAUTH_PURPOSE_KEY)
    } catch {
      purpose = 'login'
    }
    let run = inflight.get(state)
    if (!run) {
      run = (async () => {
        if (purpose === 'link') {
          setUser(await api.post<User>(`/api/auth/oauth/${provider}/link`, { code, state }))
        } else {
          await oauthLogin(provider as 'discord' | 'microsoft', code, state)
        }
        return purpose
      })()
      inflight.set(state, run)
    }
    run
      .then((p) => alive && navigate(p === 'link' ? '/settings' : '/', { replace: true }))
      .catch((e) => alive && setError(friendly(e)))
    return () => {
      alive = false
    }
  }, [valid, provider, code, state, oauthLogin, navigate, setUser])

  if (!valid || ((!code || !state) && !denied)) return <Navigate to="/login" replace />

  const message = denied ? `${label} sign-in was cancelled.` : error

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center p-4">
      <div className="glass w-full max-w-sm space-y-4 p-8 text-center" style={{ animation: 'rise 0.5s cubic-bezier(.2,.7,.2,1) both' }}>
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full border border-white/30 bg-white/15 text-white">
          {message ? provider === 'microsoft' ? <Microsoft size={26} /> : <Discord size={26} /> : <Loader2 size={26} className="animate-spin" />}
        </div>
        <h1 className="!text-2xl">{message ? 'Could not sign you in' : 'Signing you in'}</h1>
        <p className="muted break-words">{message ?? `Checking your ${label} account.`}</p>
        {message && (
          <button className="btn-primary" onClick={() => navigate('/login', { replace: true })}>
            Back to sign in
          </button>
        )}
      </div>
    </div>
  )
}
