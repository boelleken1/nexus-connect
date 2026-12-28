import { createContext, ReactNode, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { IS_PWA, api, errText, tokenStore } from './api'
import { useAuth } from './auth'
import type { AgentStatus, Broadcast, Preset, SettingsPatch, UserSettings } from './types'

export type WsState = 'connecting' | 'open' | 'closed'
export interface Toast {
  id: number
  tone: 'info' | 'good' | 'bad'
  text: string
}

const DEFAULTS: UserSettings = {
  notifications: { toasts: true, failuresOnly: false },
<<<<<<< HEAD
  appearance: { compact: false, reducedMotion: false, skin: 'normal' },
=======
  appearance: { compact: false, reducedMotion: false },
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
}

interface Live {
  presets: Preset[]
  setPresets: (p: Preset[]) => void
  broadcasts: Broadcast[]
  loading: boolean
  error: string | null
  wsState: WsState
  settings: UserSettings
  saveSettings: (patch: SettingsPatch) => Promise<void>
  toasts: Toast[]
  dismiss: (id: number) => void
  agent: AgentStatus
  refresh: () => Promise<void>
}

const Ctx = createContext<Live | null>(null)

function upsert<T extends { id: string }>(list: T[], item: T): T[] {
  const i = list.findIndex((x) => x.id === item.id)
  if (i < 0) return [item, ...list]
  const copy = [...list]
  copy[i] = item
  return copy
}

const byNewest = (a: Broadcast, b: Broadcast) => b.createdAt.localeCompare(a.createdAt)

interface WsMessage {
  type: string
  data?: any
}

export function LiveProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [presets, setPresets] = useState<Preset[]>([])
  const [broadcasts, setBroadcasts] = useState<Broadcast[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [wsState, setWsState] = useState<WsState>('closed')
  const [settings, setSettings] = useState<UserSettings>(DEFAULTS)
  const [toasts, setToasts] = useState<Toast[]>([])
  const [agent, setAgent] = useState<AgentStatus>({ connected: false, agents: [] })
  const settingsRef = useRef(settings)
  const toastId = useRef(0)

  settingsRef.current = settings

  const toast = useCallback((tone: Toast['tone'], text: string) => {
    const prefs = settingsRef.current.notifications
    if (!prefs.toasts || (prefs.failuresOnly && tone !== 'bad')) return
    const id = ++toastId.current
    setToasts((t) => [...t.slice(-3), { id, tone, text }])
    window.setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 6000)
  }, [])

  const dismiss = useCallback((id: number) => setToasts((t) => t.filter((x) => x.id !== id)), [])

  const refresh = useCallback(async () => {
    try {
      const [s, b, a] = await Promise.all([
        api.get<Preset[]>('/api/presets'),
        api.get<Broadcast[]>('/api/broadcasts?limit=100'),
        api.get<AgentStatus>('/api/agents/status').catch(() => null),
      ])
      setPresets(s)
      setBroadcasts(b)
      if (a) setAgent(a)
      setError(null)
    } catch (e) {
      setError(errText(e))
    }
  }, [])

  useEffect(() => {
    if (!user) {
      setPresets([])
      setBroadcasts([])
      setSettings(DEFAULTS)
      setAgent({ connected: false, agents: [] })
      return
    }
    setLoading(true)
    Promise.all([refresh(), api.get<UserSettings>('/api/settings').then(setSettings).catch(() => undefined)]).finally(() =>
      setLoading(false),
    )
  }, [user, refresh])

  useEffect(() => {
    const root = document.documentElement
    root.dataset.compact = String(settings.appearance.compact)
    root.dataset.motion = settings.appearance.reducedMotion ? 'reduced' : 'full'
  }, [settings])

  useEffect(() => {
    if (!user) return
    let ws: WebSocket | null = null
    let stopped = false
    let retry = 0
    let retryTimer = 0
    let pingTimer = 0

    const handle = (msg: WsMessage) => {
      switch (msg.type) {
        case 'broadcast.created':
        case 'broadcast.updated': {
          const b = msg.data as Broadcast
          if (msg.type === 'broadcast.updated' && b.status === 'sent') toast('good', 'Marked as sent. You confirmed it in the agent.')
          if (msg.type === 'broadcast.updated' && b.status === 'failed') toast('bad', b.statusDetail ?? 'The broadcast failed')
          if (msg.type === 'broadcast.updated' && b.status === 'prepared') toast('info', 'The command is on your clipboard. Paste it in Roblox, then confirm in the agent.')
          if (msg.type === 'broadcast.updated' && b.status === 'cancelled') toast('info', 'Broadcast cancelled')
          setBroadcasts((l) => upsert(l, b).sort(byNewest).slice(0, 100))
          break
        }
        case 'broadcast.deleted':
          setBroadcasts((l) => l.filter((b) => b.id !== msg.data.id))
          break
<<<<<<< HEAD
        case 'achievement.unlocked':
          window.dispatchEvent(new CustomEvent('nexus:achievement', { detail: msg.data }))
          break
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        case 'agent.presence':
          setAgent(msg.data as AgentStatus)
          break
      }
    }

    const connect = () => {
      setWsState('connecting')
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${proto}://${location.host}/ws${IS_PWA ? '?app=pwa' : ''}`)
      ws.onopen = () => ws?.send(JSON.stringify({ type: 'auth', token: tokenStore.get() }))
      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data) as WsMessage
        if (msg.type === 'ready') {
          setWsState('open')
          retry = 0
          void refresh()
          pingTimer = window.setInterval(() => {
            if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: 'ping' }))
          }, 25000)
        } else if (msg.type !== 'pong') {
          handle(msg)
        }
      }
      ws.onclose = () => {
        window.clearInterval(pingTimer)
        setWsState('closed')
        if (!stopped) retryTimer = window.setTimeout(connect, Math.min(15000, 1000 * 2 ** retry++))
      }
    }

    connect()
    return () => {
      stopped = true
      window.clearTimeout(retryTimer)
      window.clearInterval(pingTimer)
      ws?.close()
    }
  }, [user, refresh, toast])

  const saveSettings = async (patch: SettingsPatch) => {
    setSettings(await api.patch<UserSettings>('/api/settings', patch))
  }

  return (
    <Ctx.Provider
      value={{ presets, setPresets, broadcasts, loading, error, wsState, settings, saveSettings, toasts, dismiss, agent, refresh }}
    >
      {children}
    </Ctx.Provider>
  )
}

export function useLive() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useLive outside provider')
  return v
}
