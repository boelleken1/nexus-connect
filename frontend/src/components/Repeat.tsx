import { useCallback, useEffect, useState } from 'react'
import { api, errText } from '../lib/api'
import { ErrorBox, Panel } from '../lib/ui'
import { Loader2, Play } from '../lib/icons'

interface RepeatState {
  id: string
  message: string
  intervalMinutes: number
  endsAt: string | null
  nextRunAt: string | null
  runs: number
  active: boolean
  note: string | null
  stoppedReason: string | null
}

const DURATIONS: [string, number | null][] = [
  ['Until I stop it', null],
  ['1 hour', 60],
  ['3 hours', 180],
  ['6 hours', 360],
  ['12 hours', 720],
  ['24 hours', 1440],
]

const INTERVALS = [5, 10, 15, 30, 60, 120]

function when(value: string | null) {
  return value ? new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''
}

export function RepeatPanel({ message, ready }: { message: string; ready: boolean }) {
  const [state, setState] = useState<RepeatState | null>(null)
  const [interval, setIntervalMinutes] = useState(15)
  const [duration, setDuration] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    api.get<RepeatState | null>('/api/repeats').then(setState).catch(() => undefined)
  }, [])

  useEffect(() => {
    load()
    const t = window.setInterval(load, 10000)
    return () => window.clearInterval(t)
  }, [load])

  const start = async () => {
    setBusy(true)
    setError(null)
    try {
      setState(await api.post<RepeatState>('/api/repeats', { message: message.trim(), intervalMinutes: interval, durationMinutes: duration }))
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(false)
    }
  }

  const stop = async () => {
    setBusy(true)
    setError(null)
    try {
      setState(await api.del<RepeatState>('/api/repeats'))
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(false)
    }
  }

  const running = state?.active

  return (
    <Panel title="Repeat automatically">
      <p className="muted mb-3">
        The agent sends the message above again and again, and presses Enter by itself each time. Nothing is confirmed by you, and Nexus Connect cannot check in game that it arrived. Keep Roblox open and the app running.
      </p>
      {error && <ErrorBox message={error} />}
      {running ? (
        <div className="space-y-3">
          <p className="text-sm text-fg">
            Repeating &quot;{state.message}&quot; every {state.intervalMinutes} min. Sent {state.runs} {state.runs === 1 ? 'time' : 'times'}.
            {state.nextRunAt ? ` Next at ${when(state.nextRunAt)}.` : ''}
            {state.endsAt ? ` Stops at ${when(state.endsAt)}.` : ' Runs until you stop it.'}
          </p>
          {state.note && <p className="muted">{state.note}</p>}
          <button className="btn" disabled={busy} onClick={() => void stop()}>
            {busy ? <Loader2 size={15} className="animate-spin" /> : null} Stop repeating
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="rep-int" className="mb-1.5 block text-sm text-muted">Every</label>
              <select id="rep-int" className="input" value={interval} onChange={(e) => setIntervalMinutes(Number(e.target.value))}>
                {INTERVALS.map((m) => (
                  <option key={m} value={m}>{m < 60 ? `${m} minutes` : `${m / 60} ${m === 60 ? 'hour' : 'hours'}`}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="rep-dur" className="mb-1.5 block text-sm text-muted">For</label>
              <select id="rep-dur" className="input" value={duration ?? ''} onChange={(e) => setDuration(e.target.value === '' ? null : Number(e.target.value))}>
                {DURATIONS.map(([label, value]) => (
                  <option key={label} value={value ?? ''}>{label}</option>
                ))}
              </select>
            </div>
          </div>
          {state?.stoppedReason && <p className="muted">Last repeat: {state.stoppedReason}, sent {state.runs} {state.runs === 1 ? 'time' : 'times'}.</p>}
          <button className="btn-primary" disabled={busy || !ready || !message.trim()} onClick={() => void start()}>
            {busy ? <Loader2 size={16} className="animate-spin" /> : <Play size={16} />} Start repeating
          </button>
          {!message.trim() && <p className="muted">Write the message in the box above first.</p>}
        </div>
      )}
    </Panel>
  )
}
