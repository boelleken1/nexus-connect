import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from './api'
import type { Role, SsoProvider, User } from './types'

const RANK: Record<Role, number> = { viewer: 0, broadcaster: 1, admin: 2, owner: 3 }

interface AuthValue {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  ssoLogin: (provider: SsoProvider, idToken: string, nonce: string) => Promise<void>
  oauthLogin: (provider: 'discord' | 'microsoft', code: string, state: string) => Promise<void>
  setUser: (user: User) => void
  adopt: (token: string, user: User) => void
  logout: () => Promise<void>
  can: (role: Role) => boolean
}

const Ctx = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(Boolean(tokenStore.get()))

  const clear = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(clear)
    return () => setUnauthorizedHandler(null)
  }, [clear])

  useEffect(() => {
    if (!tokenStore.get()) return
    api
      .get<User>('/api/auth/me')
      .then(setUser)
      .catch(clear)
      .finally(() => setLoading(false))
  }, [clear])

  const login = async (username: string, password: string) => {
    const res = await api.post<{ accessToken: string; user: User }>('/api/auth/login', { username, password })
    tokenStore.set(res.accessToken)
    setUser(res.user)
  }

  const ssoLogin = async (provider: SsoProvider, idToken: string, nonce: string) => {
    const res = await api.post<{ accessToken: string; user: User }>('/api/auth/sso/login', { provider, idToken, nonce })
    tokenStore.set(res.accessToken)
    setUser(res.user)
  }

  const oauthLogin = async (provider: 'discord' | 'microsoft', code: string, state: string) => {
    const res = await api.post<{ accessToken: string; user: User }>(`/api/auth/oauth/${provider}/login`, { code, state })
    tokenStore.set(res.accessToken)
    setUser(res.user)
  }

  const adopt = (token: string, next: User) => {
    tokenStore.set(token)
    setUser(next)
  }

  const logout = async () => {
    try {
      await api.post('/api/auth/logout')
    } catch {
      tokenStore.clear()
    }
    clear()
  }

  const can = (role: Role) => (user ? RANK[user.role] >= RANK[role] : false)

  return <Ctx.Provider value={{ user, loading, login, ssoLogin, oauthLogin, setUser, adopt, logout, can }}>{children}</Ctx.Provider>
}

export function useAuth() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useAuth outside provider')
  return v
}
