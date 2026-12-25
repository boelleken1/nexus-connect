import { Activity, Clock, Database, KeyRound, Layers, Plug, ShieldCheck, Sparkle, TerminalSquare, Trophy, Wifi } from '../lib/icons'
import type { AchievementDef, Rarity } from './catalog'

const ICONS = {
  sparkle: Sparkle,
  monitor: Sparkle,
  clock: Clock,
  layers: Layers,
  terminal: TerminalSquare,
  wifi: Wifi,
  plug: Plug,
  key: KeyRound,
  activity: Activity,
  database: Database,
  shield: ShieldCheck,
  trophy: Trophy,
}

export const RARITY_TONE: Record<Rarity, string> = {
  Common: 'text-muted border-edge/30',
  Uncommon: 'text-signal border-signal/45',
  Rare: 'text-accent border-accent/60',
  Epic: 'text-brand-soft border-brand/60',
  Legendary: 'text-candle border-candle/60',
}

export function AchIcon({ def, size = 20 }: { def: AchievementDef; size?: number }) {
  const Icon = ICONS[def.icon]
  return <Icon size={size} />
}

export function RarityBadge({ rarity }: { rarity: Rarity }) {
  return <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${RARITY_TONE[rarity]}`}>{rarity}</span>
}
