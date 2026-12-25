import { Link } from 'react-router-dom'
import { X } from '../lib/icons'
import { BY_ID, THEMES } from './catalog'
import { AchIcon, RarityBadge } from './parts'
import { useEggs } from './store'

export default function EggToasts() {
  const { toasts, dismissToast } = useEggs()
  return (
    <div className="pointer-events-none fixed right-4 top-4 z-[85] flex w-[min(22rem,calc(100vw-2rem))] flex-col gap-3" aria-live="polite">
      {toasts.map((t) => {
        if (t.kind === 'achievement' && t.achievementId) {
          const def = BY_ID[t.achievementId]
          if (!def) return null
          return (
            <div key={t.id} className="egg-toast pointer-events-auto relative flex gap-3 rounded-2xl border border-candle/40 p-4 shadow-2xl" style={{ background: 'var(--toast)' }} role="status">
              <span className="egg-icon flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-candle/15 text-candle">
                <AchIcon def={def} size={22} />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-[11px] uppercase tracking-wider text-muted">Achievement unlocked</p>
                <p className="break-words text-sm font-medium text-fg">{def.name}</p>
                <p className="muted mt-0.5 break-words text-xs">{def.description}</p>
                <div className="mt-2 flex items-center gap-2">
                  <RarityBadge rarity={def.rarity} />
                  <Link to="/achievements" className="text-xs text-accent underline-offset-2 hover:underline" onClick={() => dismissToast(t.id)}>View</Link>
                </div>
              </div>
              <button className="absolute right-2 top-2 text-muted hover:text-fg" onClick={() => dismissToast(t.id)} aria-label="Dismiss">
                <X size={14} />
              </button>
            </div>
          )
        }
        const theme = THEMES.find((x) => x.id === t.themeId)
        if (!theme) return null
        return (
          <div key={t.id} className="egg-toast pointer-events-auto relative flex items-center gap-3 rounded-2xl border border-edge/25 p-3 shadow-2xl" style={{ background: 'var(--toast)' }} role="status">
            <span className="h-9 w-9 shrink-0 rounded-lg" style={{ background: `linear-gradient(135deg, ${theme.swatch[0]}, ${theme.swatch[1]})` }} />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-fg">New theme: {theme.name}</p>
              <Link to="/settings#themes" className="text-xs text-accent underline-offset-2 hover:underline" onClick={() => dismissToast(t.id)}>Pick it in Settings</Link>
            </div>
            <button className="text-muted hover:text-fg" onClick={() => dismissToast(t.id)} aria-label="Dismiss">
              <X size={14} />
            </button>
          </div>
        )
      })}
    </div>
  )
}
