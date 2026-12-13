import { api } from './api'

export const OAUTH_PURPOSE_KEY = 'nexus.oauth.purpose'

export type OAuthProvider = 'google' | 'discord'

export const redirectUriFor = (provider: OAuthProvider) => `${window.location.origin}/auth/${provider}`

export async function oauthRedirect(provider: OAuthProvider, purpose: 'login' | 'link'): Promise<void> {
  const res = await api.post<{ url: string }>(`/api/auth/oauth/${provider}/start`, { purpose, redirectUri: redirectUriFor(provider) })
  try {
    sessionStorage.setItem(OAUTH_PURPOSE_KEY, purpose)
  } catch {
    throw new Error('This window blocks the storage that sign-in needs')
  }
  window.location.assign(res.url)
}
