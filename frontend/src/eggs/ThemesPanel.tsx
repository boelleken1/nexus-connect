import { Check, Lock } from '../lib/icons'
import { BY_ID, THEMES } from './catalog'
import { useEggs } from './store'

export default function ThemesPanel() {
  const { themes, skin, setSkin } = useEggs()
  return (
    <ul className="grid gap-3 sm:grid-cols-2" aria-label="Themes">
      {THEMES.map((t) => {
        const open = themes.includes(t.id)
        const active = skin === t.id
        return (
          <li key={t.id}>
            <button
              type="button"
              disabled={!open}
              aria-pressed={active}
              onClick={() => void setSkin(t.id)}
              className={`lift group flex w-full gap-3 rounded-2xl border p-3 text-left ${active ? 'border-brand bg-brand/15' : 'border-edge/20 bg-surface/5'} ${open ? '' : 'cursor-not-allowed opacity-70'}`}
            >
              <span className="relative h-16 w-20 shrink-0 overflow-hidden rounded-xl border border-white/10" style={{ background: `linear-gradient(135deg, ${t.swatch[0]} 0%, ${t.swatch[0]} 45%, ${t.swatch[1]} 100%)` }} aria-hidden="true">
                <span className="absolute bottom-1.5 left-1.5 h-2.5 w-9 rounded-full" style={{ background: t.swatch[2], opacity: open ? 1 : 0.25 }} />
                {!open && <span className="absolute inset-0 flex items-center justify-center bg-black/40 text-white"><Lock size={18} /></span>}
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-2 text-sm font-medium text-fg">
                  {open || !t.secret ? t.name : 'Secret theme'}
                  {active && <Check size={14} className="text-signal" />}
                </span>
                <span className="muted mt-0.5 block break-words text-xs">
                  {open ? t.description : `Locked. ${t.hint}`}
                </span>
                <span className="mt-1 block text-[11px] text-faint">
                  {active ? 'In use' : open ? (t.secret ? `Unlocked by ${BY_ID[t.unlockedBy ?? '']?.name ?? 'a secret'}` : 'Available') : 'Locked'}
                </span>
              </span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}
