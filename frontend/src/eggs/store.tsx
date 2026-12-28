import { ReactNode, createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api } from '../lib/api'
import { useLive } from '../lib/live'
import { storedTheme } from '../lib/theme'
import { ACTIVE_STATUSES } from '../lib/ui'
import { BY_ID, THEMES } from './catalog'
import { createKeyDetector, createStreak, isTypingTarget } from './detectors'
import { chime } from './sound'
import { applySkin, storedSkin } from './skins'

export type OverlayName =
  | 'golden'
  | 'retro'
  | 'konami'
  | 'credits'
  | 'dev'
  | 'ghost'
  | 'forgotten'
  | 'matrix'
  | 'timeline'
  | 'beyond'
  | 'final'
  | 'archive'
  | 'timetravel'
  | 'nostalgia'

const REWARD_OVERLAY: Record<string, OverlayName> = {
  first_contact: 'golden',
  retro_revival: 'retro',
  konami_secret: 'konami',
  curious_explorer: 'credits',
  developers_access: 'dev',
  ghost_in_the_machine: 'ghost',
  forgotten_message: 'forgotten',
  the_matrix: 'matrix',
  digital_archaeologist: 'timeline',
  beyond_the_application: 'beyond',
  final_secret: 'final',
}

export const REPLAYABLE = REWARD_OVERLAY

export interface EggToast {
  id: number
  kind: 'achievement' | 'theme'
  achievementId?: string
  themeId?: string
}

interface Snapshot {
  unlocked: Record<string, string>
  themes: string[]
}

interface UnlockEvent {
  id: string
  theme: string | null
}

interface Eggs {
  unlocked: Record<string, string>
  themes: string[]
  count: number
  loaded: boolean
  toasts: EggToast[]
  dismissToast: (id: number) => void
  overlay: OverlayName | null
  showOverlay: (name: OverlayName) => void
  closeOverlay: () => void
  unlock: (id: string) => Promise<void>
  progress: (key: string) => Promise<void>
  submitFinal: (code: string) => Promise<string | null>
  skin: string
  shownSkin: string
  morph: { from: string; to: string } | null
  setSkin: (id: string) => Promise<void>
  muted: boolean
  setMuted: (m: boolean) => void
  goldPulse: boolean
}

const Ctx = createContext<Eggs | null>(null)

function readMuted() {
  try {
    return window.localStorage.getItem('nexus.eggs.mute') === '1'
  } catch {
    return false
  }
}

export function EggProvider({ children }: { children: ReactNode }) {
  const { broadcasts, settings, saveSettings } = useLive()
  const [snapshot, setSnapshot] = useState<Snapshot>({ unlocked: {}, themes: ['normal', 'christmas'] })
  const [loaded, setLoaded] = useState(false)
  const [toasts, setToasts] = useState<EggToast[]>([])
  const [overlay, setOverlay] = useState<OverlayName | null>(null)
  const [muted, setMutedState] = useState(readMuted)
  const [goldPulse, setGoldPulse] = useState(false)
  const toastId = useRef(0)
  const busy = useRef(false)
  const inflight = useRef(new Set<string>())
  const snapshotRef = useRef(snapshot)
  const mutedRef = useRef(muted)
  const overlayRef = useRef<OverlayName | null>(null)

  snapshotRef.current = snapshot
  mutedRef.current = muted
  overlayRef.current = overlay
  busy.current = broadcasts.some((b) => ACTIVE_STATUSES.includes(b.status))

  const skin = settings.appearance.skin || 'normal'

  const [shownSkin, setShownSkin] = useState(() => storedSkin())
  const [morph, setMorph] = useState<{ from: string; to: string } | null>(null)
  const shownRef = useRef(shownSkin)
  const timers = useRef<number[]>([])

  const transitionTo = useCallback((target: string, animate: boolean) => {
    const from = shownRef.current
    if (target === from) return
    timers.current.forEach((t) => window.clearTimeout(t))
    timers.current = []
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const involves = from === 'nostalgia' || target === 'nostalgia'
    const commit = () => {
      shownRef.current = target
      applySkin(target)
      setShownSkin(target)
    }
    if (!animate || calm || !involves) {
      setMorph(null)
      commit()
      return
    }
    setMorph({ from, to: target })
    timers.current.push(window.setTimeout(commit, 560))
    timers.current.push(window.setTimeout(() => setMorph(null), 1100))
  }, [])

  const firstSkin = useRef(true)
  useEffect(() => {
    const target = snapshot.themes.includes(skin) || !loaded ? skin : 'normal'
    transitionTo(target, !firstSkin.current)
    if (loaded) firstSkin.current = false
  }, [skin, snapshot.themes, loaded, transitionTo])

  useEffect(() => {
    api
      .get<Snapshot>('/api/achievements')
      .then((s) => {
        setSnapshot(s)
        setLoaded(true)
      })
      .catch(() => setLoaded(true))
  }, [])

  const pushToast = useCallback((t: Omit<EggToast, 'id'>) => {
    const id = ++toastId.current
    setToasts((l) => [...l.slice(-3), { ...t, id }])
    window.setTimeout(() => setToasts((l) => l.filter((x) => x.id !== id)), 7000)
  }, [])

  const dismissToast = useCallback((id: number) => setToasts((l) => l.filter((x) => x.id !== id)), [])

  const celebrate = useCallback(
    (event: UnlockEvent, next: Snapshot) => {
      setSnapshot(next)
      pushToast({ kind: 'achievement', achievementId: event.id })
      if (!mutedRef.current) chime()
      if (event.theme) window.setTimeout(() => pushToast({ kind: 'theme', themeId: event.theme ?? undefined }), 900)
      const reward = REWARD_OVERLAY[event.id]
      if (!reward || busy.current) return
      if (reward === 'golden') {
        setGoldPulse(true)
        window.setTimeout(() => setGoldPulse(false), 4500)
      } else {
        window.setTimeout(() => {
          if (!overlayRef.current && !busy.current) setOverlay(reward)
        }, 1200)
      }
    },
    [pushToast],
  )

  const handleResult = useCallback(
    (r: { newlyUnlocked: boolean; event: UnlockEvent | null } & Snapshot) => {
      if (r.newlyUnlocked && r.event) celebrate(r.event, { unlocked: r.unlocked, themes: r.themes })
      else setSnapshot({ unlocked: r.unlocked, themes: r.themes })
    },
    [celebrate],
  )

  const unlock = useCallback(
    async (id: string) => {
      if (!BY_ID[id] || id in snapshotRef.current.unlocked || inflight.current.has(id)) return
      inflight.current.add(id)
      try {
        handleResult(await api.post(`/api/achievements/${id}/unlock`))
      } catch {
        return
      } finally {
        inflight.current.delete(id)
      }
    },
    [handleResult],
  )

  const progress = useCallback(
    async (key: string) => {
      try {
        handleResult(await api.post('/api/achievements/progress', { key }))
      } catch {
        return
      }
    },
    [handleResult],
  )

  const submitFinal = useCallback(
    async (code: string) => {
      try {
        handleResult(await api.post('/api/achievements/final', { code }))
        return null
      } catch (e) {
        return e instanceof Error ? e.message : 'That is not the code'
      }
    },
    [handleResult],
  )

  const unlockRef = useRef(unlock)
  unlockRef.current = unlock
  const progressRef = useRef(progress)
  progressRef.current = progress

  useEffect(() => {
    const feed = createKeyDetector((id) => void unlockRef.current(id))
    const onKey = (e: KeyboardEvent) => {
      if (isTypingTarget(e.target)) return
      feed(e)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => {
    const rules = [
      { sel: '[data-egg-logo]', streak: createStreak(7), fire: () => void unlockRef.current('first_contact') },
      { sel: '[data-egg-version]', streak: createStreak(10), fire: () => void unlockRef.current('curious_explorer') },
      { sel: '[data-egg-theme-selector]', streak: createStreak(5), when: () => storedTheme() === 'dark', fire: () => void unlockRef.current('hidden_frequency') },
      { sel: '[data-egg-status]', streak: createStreak(4), fire: () => void progressRef.current('beyond.app') },
    ]
    const onClick = (e: MouseEvent) => {
      const target = e.target as Element | null
      for (const r of rules) {
        if (target?.closest?.(r.sel) && (!r.when || r.when())) {
          if (r.streak.hit()) r.fire()
        } else {
          r.streak.reset()
        }
      }
    }
    document.addEventListener('click', onClick)
    return () => document.removeEventListener('click', onClick)
  }, [])

  useEffect(() => {
    const onRemote = (e: Event) => {
      const event = (e as CustomEvent<UnlockEvent>).detail
      if (!event?.id) return
      api
        .get<Snapshot>('/api/achievements')
        .then((s) => celebrate(event, s))
        .catch(() => undefined)
    }
    window.addEventListener('nexus:achievement', onRemote)
    return () => window.removeEventListener('nexus:achievement', onRemote)
  }, [celebrate])

  const setSkin = useCallback(
    async (id: string) => {
      if (!snapshotRef.current.themes.includes(id) || !THEMES.some((t) => t.id === id)) return
      transitionTo(id, true)
      await saveSettings({ appearance: { skin: id } })
    },
    [saveSettings, transitionTo],
  )

  const setMuted = useCallback((m: boolean) => {
    setMutedState(m)
    try {
      window.localStorage.setItem('nexus.eggs.mute', m ? '1' : '0')
    } catch {
      return
    }
  }, [])

  const value = useMemo<Eggs>(
    () => ({
      unlocked: snapshot.unlocked,
      themes: snapshot.themes,
      count: Object.keys(snapshot.unlocked).length,
      loaded,
      toasts,
      dismissToast,
      overlay,
      showOverlay: setOverlay,
      closeOverlay: () => setOverlay(null),
      unlock,
      progress,
      submitFinal,
      skin,
      shownSkin,
      morph,
      setSkin,
      muted,
      setMuted,
      goldPulse,
    }),
    [snapshot, loaded, toasts, dismissToast, overlay, unlock, progress, submitFinal, skin, shownSkin, morph, setSkin, muted, setMuted, goldPulse],
  )

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useEggs() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useEggs outside provider')
  return v
}
