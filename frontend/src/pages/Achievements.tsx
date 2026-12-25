import { FormEvent, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Lock } from '../lib/icons'
import { Panel, fmt } from '../lib/ui'
import { ACHIEVEMENTS, CATEGORIES, FINAL_REQUIRES } from '../eggs/catalog'
import { AchIcon, RarityBadge } from '../eggs/parts'
import { REPLAYABLE, useEggs } from '../eggs/store'

const TOTAL = ACHIEVEMENTS.length

function FinalPanel() {
  const { unlocked, submitFinal, showOverlay } = useEggs()
  const [revealed, setRevealed] = useState<string[]>([])
  const [code, setCode] = useState('')
  const [problem, setProblem] = useState<string | null>(null)
  const ready = FINAL_REQUIRES.every((a) => a.id in unlocked)
  if (!ready) return null
  const done = 'final_secret' in unlocked

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setProblem(await submitFinal(code))
  }

  return (
    <Panel title="The symbols">
      <p className="muted mb-3">Every achievement left a symbol behind. Touch a symbol to see what it stands for, then read them in order.</p>
      <div className="flex flex-wrap gap-2">
        {FINAL_REQUIRES.map((a) => {
          const open = revealed.includes(a.id)
          return (
            <button key={a.id} type="button" className="chip !px-0 h-12 w-12 justify-center font-mono text-lg" aria-pressed={open} aria-label={`Symbol of ${a.name}`} onClick={() => setRevealed((r) => (r.includes(a.id) ? r : [...r, a.id]))}>
              {open ? a.letter : a.symbol}
            </button>
          )
        })}
      </div>
      {done ? (
        <button className="btn mt-4" onClick={() => showOverlay('final')}>Replay the final message</button>
      ) : (
        <form onSubmit={submit} className="mt-4 flex flex-wrap items-start gap-2">
          <div className="min-w-0 flex-1 basis-48">
            <label htmlFor="final-code" className="mb-1 block text-xs text-muted">Final code</label>
            <input id="final-code" className="input font-mono uppercase tracking-widest" value={code} onChange={(e) => setCode(e.target.value)} maxLength={40} autoComplete="off" aria-invalid={problem ? true : undefined} />
            {problem && <p className="mt-1 text-xs text-blood" role="alert">{problem}</p>}
          </div>
          <button className="btn-primary mt-5" disabled={!code.trim()}>Enter</button>
        </form>
      )}
    </Panel>
  )
}

export default function Achievements() {
  const { unlocked, count, loaded, showOverlay, muted, setMuted } = useEggs()
  if (loaded && count === 0) return <Navigate to="/" replace />
  const pct = Math.round((count / TOTAL) * 100)
  const golden = 'final_secret' in unlocked

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1>Achievements</h1>
          <p className="muted">Secrets you found in Nexus Connect.</p>
        </div>
        {golden && <span className="egg-badge-chip rounded-full border border-[#e6b84a]/70 bg-[#e6b84a]/10 px-3 py-1 text-xs font-medium text-[#e6b84a]">★ The One Who Found Everything</span>}
      </div>

      <Panel>
        <div className="flex items-center justify-between gap-3 text-sm">
          <span className="font-medium text-fg">{count} of {TOTAL} unlocked</span>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-muted">
            <input type="checkbox" className="accent-[rgb(var(--brand))]" checked={!muted} onChange={(e) => setMuted(!e.target.checked)} /> Sound
          </label>
        </div>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-surface/15" role="progressbar" aria-valuemin={0} aria-valuemax={TOTAL} aria-valuenow={count} aria-label="Achievements unlocked">
          <div className="h-full rounded-full bg-brand transition-[width] duration-700 ease-out" style={{ width: `${pct}%` }} />
        </div>
      </Panel>

      <FinalPanel />

      {CATEGORIES.map((category) => (
        <section key={category} className="space-y-3">
          <h2 className="text-xs font-medium uppercase tracking-widest text-muted">{category}</h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {ACHIEVEMENTS.filter((a) => a.category === category).map((a, i) => {
              const at = unlocked[a.id]
              const replay = REPLAYABLE[a.id]
              return (
                <li key={a.id} className="glass rise flex gap-3 p-4" style={{ ['--i' as string]: i }}>
                  <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${at ? (a.id === 'final_secret' ? 'bg-[#e6b84a]/20 text-[#e6b84a]' : 'bg-brand/25 text-fg') : 'bg-surface/10 text-faint'}`}>
                    {at ? <AchIcon def={a} /> : <span className="text-lg font-medium">?</span>}
                  </span>
                  <div className="min-w-0 flex-1">
                    {at ? (
                      <>
                        <p className="break-words text-sm font-medium text-fg">{a.name}</p>
                        <p className="muted break-words text-xs">{a.description}</p>
                        <div className="mt-2 flex flex-wrap items-center gap-2">
                          <RarityBadge rarity={a.rarity} />
                          <span className="text-xs text-muted">Unlocked {fmt(at)}</span>
                        </div>
                        <p className="mt-1.5 text-xs text-muted">Reward: {a.reward}</p>
                        {a.symbol && a.id !== 'digital_time_traveller' && <p className="mt-1 font-mono text-xs text-faint">Symbol {a.symbol}</p>}
                        {replay && replay !== 'golden' && <button className="chip mt-2 !px-3 !py-1 text-xs" onClick={() => showOverlay(replay)}>Replay</button>}
                      </>
                    ) : (
                      <>
                        <p className="flex items-center gap-1.5 text-sm font-medium text-muted"><Lock size={13} /> Locked</p>
                        <p className="text-xs text-faint">{a.category}</p>
                        <p className="muted mt-1 break-words text-xs">{a.hint}</p>
                      </>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </div>
  )
}
