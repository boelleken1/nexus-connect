import { api } from './api'
import type { SsoProvider } from './types'

const GOOGLE_SRC = 'https://accounts.google.com/gsi/client'

interface GoogleId {
  initialize: (config: { client_id: string; nonce: string; callback: (r: { credential?: string }) => void; use_fedcm_for_prompt?: boolean }) => void
  renderButton: (el: HTMLElement, options: Record<string, unknown>) => void
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } }
  }
}

const loading = new Map<string, Promise<void>>()

function loadScript(src: string): Promise<void> {
  const existing = loading.get(src)
  if (existing) return existing
  const promise = new Promise<void>((resolve, reject) => {
    const el = document.createElement('script')
    el.src = src
    el.async = true
    el.onload = () => resolve()
    el.onerror = () => {
      loading.delete(src)
      el.remove()
      reject(new Error('Could not load the sign-in script. Check your connection or ad blocker.'))
    }
    document.head.appendChild(el)
  })
  loading.set(src, promise)
  return promise
}

export async function newNonce(provider: SsoProvider): Promise<string> {
  const res = await api.post<{ nonce: string }>('/api/auth/sso/nonce', { provider })
  return res.nonce
}

export async function mountGoogle(
  el: HTMLElement,
  clientId: string,
  onToken: (idToken: string, nonce: string) => void,
): Promise<void> {
  await loadScript(GOOGLE_SRC)
  const nonce = await newNonce('google')
  const google = window.google
  if (!google) throw new Error('Google sign-in did not load')
  google.accounts.id.initialize({
    client_id: clientId,
    nonce,
    use_fedcm_for_prompt: true,
    callback: (r) => {
      if (r.credential) onToken(r.credential, nonce)
    },
  })
  el.innerHTML = ''
  google.accounts.id.renderButton(el, {
    type: 'standard',
    theme: 'outline',
    size: 'large',
    shape: 'pill',
    text: 'continue_with',
    logo_alignment: 'left',
    width: Math.max(200, Math.min(400, el.clientWidth || 320)),
  })
}

export const OAUTH_PURPOSE_KEY = 'nexus.oauth.purpose'

export async function oauthRedirect(provider: 'discord' | 'microsoft', purpose: 'login' | 'link'): Promise<void> {
  const res = await api.post<{ url: string }>(`/api/auth/oauth/${provider}/start`, { purpose })
  try {
    sessionStorage.setItem(OAUTH_PURPOSE_KEY, purpose)
  } catch {
    throw new Error('This window blocks the storage sign-in needs')
  }
  window.location.assign(res.url)
}
