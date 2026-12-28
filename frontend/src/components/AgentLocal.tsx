import { useEffect, useState } from 'react'
import { api, errText } from '../lib/api'
import { ErrorBox, Notice, Panel, Toggle } from '../lib/ui'

interface Values {
  focus_game: boolean
  auto_paste: boolean
  panel_hotkey: string
  remember_panel: boolean
}

export function AgentLocal() {
  const [values, setValues] = useState<Values | null>(null)
  const [lines, setLines] = useState<string[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [note, setNote] = useState<string | null>(null)

  useEffect(() => {
    api.get<{ settings: Values | null }>('/api/shell/agent').then((r) => setValues(r.settings)).catch(() => setValues(null))
  }, [])

  if (!values) return null

  const save = async (next: Values) => {
    setValues(next)
    setError(null)
    try {
      const r = await api.put<{ settings: Values | null }>('/api/shell/agent', next)
      if (r.settings) setValues(r.settings)
      setNote('Saved')
    } catch (e) {
      setError(errText(e))
    }
  }

  const resetPanel = async () => {
    setError(null)
    try {
      await api.post('/api/shell/agent/panel-reset')
      setNote('Next time the agent will press the panel key first')
    } catch (e) {
      setError(errText(e))
    }
  }

  const check = async () => {
    setError(null)
    try {
      setLines((await api.get<{ lines: string[] }>('/api/shell/agent/roblox')).lines)
    } catch (e) {
      setError(errText(e))
    }
  }

  return (
    <Panel title="Agent on this computer">
      {error && <ErrorBox message={error} />}
      {note && <Notice tone="info">{note}</Notice>}
      <div className="space-y-4">
        <Toggle checked={values.focus_game} onChange={(v) => void save({ ...values, focus_game: v })} label="Bring Roblox to the front" hint="The agent switches to the game window before pasting." />
        <Toggle checked={values.auto_paste} onChange={(v) => void save({ ...values, auto_paste: v })} label="Paste the command by itself" hint="Off means the command is only copied and you paste it." />
        <div>
          <label htmlFor="panel-key" className="mb-1.5 block text-sm font-medium text-fg">Key that opens the command panel</label>
          <input id="panel-key" className="input max-w-[12rem]" placeholder="f2" maxLength={40} value={values.panel_hotkey} onChange={(e) => setValues({ ...values, panel_hotkey: e.target.value })} onBlur={() => void save(values)} />
          <p className="mt-1 text-xs text-muted">Example: f2. Leave empty if the panel is always open.</p>
        </div>
        <Toggle
          checked={values.remember_panel}
          onChange={(v) => void save({ ...values, remember_panel: v })}
          label="Do not press that key again while the panel should be open"
          hint="The agent cannot see the screen. It remembers that it opened the panel, so it does not close it with a second press."
        />
        <div className="flex flex-wrap gap-2">
          <button className="btn" onClick={() => void resetPanel()}>Panel is closed now</button>
          <button className="btn" onClick={() => void check()}>Check Roblox</button>
        </div>
        {lines && (
          <ul className="space-y-1 text-xs text-muted">
            {lines.length === 0 ? <li>No windows to show.</li> : lines.map((l, i) => <li key={i} className="break-words">{l}</li>)}
          </ul>
        )}
      </div>
    </Panel>
  )
}
