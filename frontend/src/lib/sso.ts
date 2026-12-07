import { api } from './api'
import type { SsoProvider } from './types'

const GOOGLE_SRC = 'https://accounts.google.com/gsi/client'
const APPLE_SRC = 'https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js'

interface GoogleId {
  initialize: (config: { client_id: string; nonce: string; callback: (r: { credential?: string }) => void; use_fedcm_for_prompt?: boolean }) => void
  renderButton: (el: HTMLElement, options: Record<string, unknown>) => void
}

interface AppleAuth {
  init: (config: { clientId: string; scope: string; redirectURI: string; nonce: string; usePopup: boolean }) => void
  signIn: () => Promise<{ authorization?: { id_token?: string } }>
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } }
    AppleID?: { auth: AppleAuth }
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

export async function appleSignIn(clientId: string, redirectUri: string): Promise<{ idToken: string; nonce: string }> {
  await loadScript(APPLE_SRC)
  const nonce = await newNonce('apple')
  const apple = window.AppleID
  if (!apple) throw new Error('Apple sign-in did not load')
  apple.auth.init({ clientId, scope: 'name email', redirectURI: redirectUri, nonce, usePopup: true })
  try {
    const res = await apple.auth.signIn()
    const idToken = res.authorization?.id_token
    if (!idToken) throw new Error('Apple did not return a sign-in token')
    return { idToken, nonce }
  } catch (e) {
    const code = (e as { error?: string }).error
    if (code === 'popup_closed_by_user' || code === 'user_cancelled_authorize') throw new Error('Sign-in was cancelled')
    throw e instanceof Error ? e : new Error('Apple sign-in failed')
  }
}

export const DISCORD_PURPOSE_KEY = 'nexus.discord.purpose'

export async function discordRedirect(purpose: 'login' | 'link'): Promise<void> {
  const res = await api.post<{ url: string }>('/api/auth/discord/start', { purpose })
  try {
    sessionStorage.setItem(DISCORD_PURPOSE_KEY, purpose)
  } catch {
    throw new Error('This browser blocks the storage Discord sign-in needs')
  }
  window.location.assign(res.url)
}
