import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from './api'
import type { Role, User } from './types'
import type { OAuthProvider } from './sso'

<<<<<<< HEAD
const RANK: Record<Role, number> = { user: 0, owner: 1 }
=======
const RANK: Record<Role, number> = { viewer: 0, broadcaster: 1, admin: 2, owner: 3 }
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

interface AuthValue {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  oauthLogin: (provider: OAuthProvider, code: string, state: string) => Promise<void>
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
    const onStorage = (e: StorageEvent) => {
      if (e.key !== tokenStore.key) return
      if (!e.newValue) setUser(null)
      else if (e.newValue !== e.oldValue) {
        api.get<User>('/api/auth/me').then(setUser).catch(() => undefined)
      }
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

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

  const oauthLogin = async (provider: OAuthProvider, code: string, state: string) => {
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

  return <Ctx.Provider value={{ user, loading, login, oauthLogin, setUser, adopt, logout, can }}>{children}</Ctx.Provider>
}

export function useAuth() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useAuth outside provider')
  return v
}
