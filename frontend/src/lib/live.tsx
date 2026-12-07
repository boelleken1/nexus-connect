import { createContext, ReactNode, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { api, errText, tokenStore } from './api'
import { useAuth } from './auth'
import type { AgentStatus, Broadcast, Server, SettingsPatch, UserSettings } from './types'

export type WsState = 'connecting' | 'open' | 'closed'
export interface Toast {
  id: number
  tone: 'info' | 'good' | 'bad'
  text: string
}

const DEFAULTS: UserSettings = {
  notifications: { toasts: true, failuresOnly: false },
  appearance: { compact: false, reducedMotion: false },
}

interface Live {
  servers: Server[]
  broadcasts: Broadcast[]
  loading: boolean
  error: string | null
  wsState: WsState
  settings: UserSettings
  saveSettings: (patch: SettingsPatch) => Promise<void>
  toasts: Toast[]
  dismiss: (id: number) => void
  devPing: string | null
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
  const [servers, setServers] = useState<Server[]>([])
  const [broadcasts, setBroadcasts] = useState<Broadcast[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [wsState, setWsState] = useState<WsState>('closed')
  const [settings, setSettings] = useState<UserSettings>(DEFAULTS)
  const [toasts, setToasts] = useState<Toast[]>([])
  const [devPing, setDevPing] = useState<string | null>(null)
  const [agent, setAgent] = useState<AgentStatus>({ connected: false, agents: [] })
  const settingsRef = useRef(settings)
  const serversRef = useRef<Server[]>([])
  const toastId = useRef(0)

  settingsRef.current = settings
  serversRef.current = servers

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
        api.get<Server[]>('/api/servers'),
        api.get<Broadcast[]>('/api/broadcasts?limit=100'),
        api.get<AgentStatus>('/api/agents/status').catch(() => null),
      ])
      setServers(s)
      setBroadcasts(b)
      if (a) setAgent(a)
      setError(null)
    } catch (e) {
      setError(errText(e))
    }
  }, [])

  useEffect(() => {
    if (!user) {
      setServers([])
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
        case 'server.updated': {
          const next = msg.data as Server
          const prev = serversRef.current.find((s) => s.id === next.id)
          if (prev && prev.online !== next.online) {
            toast(next.online ? 'good' : 'bad', `${next.name} is ${next.online ? 'online' : 'offline'}`)
          }
          setServers((l) => upsert(l, next).sort((a, b) => a.name.localeCompare(b.name)))
          break
        }
        case 'server.deleted':
          setServers((l) => l.filter((s) => s.id !== msg.data.id))
          break
        case 'broadcast.created':
        case 'broadcast.updated': {
          const b = msg.data as Broadcast
          if (msg.type === 'broadcast.updated' && b.status === 'sent')
            toast('good', b.deliveryMode === 'agent-operator' ? `You confirmed the broadcast for ${b.serverName}` : `Delivered to ${b.serverName}`)
          if (msg.type === 'broadcast.updated' && b.status === 'failed') toast('bad', `Broadcast to ${b.serverName} failed`)
          if (msg.type === 'broadcast.updated' && b.status === 'prepared') toast('info', `Command ready on your PC for ${b.serverName}. Run it in game, then confirm in the agent.`)
          if (msg.type === 'broadcast.updated' && b.status === 'cancelled') toast('info', `Broadcast to ${b.serverName} cancelled`)
          setBroadcasts((l) => upsert(l, b).sort(byNewest).slice(0, 100))
          break
        }
        case 'broadcast.deleted':
          setBroadcasts((l) => l.filter((b) => b.id !== msg.data.id))
          break
        case 'agent.presence':
          setAgent(msg.data as AgentStatus)
          break
        case 'dev.ping':
          setDevPing(msg.data.at)
          toast('info', 'WebSocket test received')
          break
      }
    }

    const connect = () => {
      setWsState('connecting')
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${proto}://${location.host}/ws`)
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
      value={{ servers, broadcasts, loading, error, wsState, settings, saveSettings, toasts, dismiss, devPing, agent, refresh }}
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
