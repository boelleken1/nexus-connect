import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'

export type UpdateStatus = {
  state: string
  label: string
  current: string
  version: string | null
  notes: string | null
  progress: number
  error: string | null
  canCheck: boolean
  canInstall: boolean
}

export type ShellInfo = {
  version: string
  update: UpdateStatus
  agent: { state: string; detail: string }
  connection: { mode: 'host' | 'join'; url: string }
}

const BUSY = ['checking', 'downloading', 'installing', 'restarting', 'available']

export function useShell(enabled: boolean) {
  const [info, setInfo] = useState<ShellInfo | null>(null)
  const busy = useRef(false)
  const load = useCallback(() => {
    if (!enabled) return
    api
      .get<ShellInfo>('/api/shell')
      .then((data) => {
        busy.current = BUSY.includes(data.update.state)
        setInfo(data)
      })
      .catch(() => {
        setInfo(null)
      })
  }, [enabled])
  useEffect(() => {
    if (!enabled) {
      setInfo(null)
      return
    }
    load()
    let timer = 0
    const tick = () => {
      load()
      timer = window.setTimeout(tick, busy.current ? 1000 : 15000)
    }
    timer = window.setTimeout(tick, 1000)
    return () => window.clearTimeout(timer)
  }, [enabled, load])
  const check = useCallback(async () => {
    const data = await api.post<ShellInfo>('/api/shell/update/check', {})
    busy.current = true
    setInfo(data)
  }, [])
  const install = useCallback(async () => {
    const data = await api.post<ShellInfo>('/api/shell/update/install', {})
    busy.current = true
    setInfo(data)
  }, [])
  return { info, check, install, reload: load }
}
