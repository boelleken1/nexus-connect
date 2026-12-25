import { useEffect, useRef, useState } from 'react'
import { VERSION_HISTORY } from './catalog'
import { useEggs } from './store'

const APP_VERSION = '0.1.0'

export default function AboutPanel() {
  const { unlock, showOverlay, unlocked } = useEggs()
  const [note, setNote] = useState<string | null>(null)
  const hold = useRef(0)

  useEffect(() => () => window.clearTimeout(hold.current), [])

  const startHold = () => {
    window.clearTimeout(hold.current)
    hold.current = window.setTimeout(() => void unlock('forgotten_message'), 5000)
  }
  const stopHold = () => window.clearTimeout(hold.current)

  const found = () => {
    void unlock('digital_archaeologist')
    if ('digital_archaeologist' in unlocked) showOverlay('timeline')
    setNote('first light')
  }

  return (
    <div className="space-y-4 text-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <p className="font-medium text-fg">Nexus Connect</p>
          <p className="muted">Broadcasts for Emergency Hamburg private servers.</p>
        </div>
        <button type="button" data-egg-version className="select-none rounded-lg px-2 py-1 font-mono text-xs text-muted hover:text-fg" aria-label={`Version ${APP_VERSION}`}>
          Version {APP_VERSION}
        </button>
      </div>

      <div>
        <p className="mb-2 text-xs font-medium uppercase tracking-widest text-muted">Version history</p>
        <ol className="space-y-1">
          {VERSION_HISTORY.map((v) => (
            <li key={v.id}>
              <button
                type="button"
                className="w-full rounded-xl px-3 py-2 text-left transition-colors hover:bg-surface/10"
                onClick={() => v.oldest && showOverlay('timetravel')}
                aria-label={v.title}
              >
                <span className="block text-sm text-fg">{v.title}{v.date ? <span className="ml-2 text-xs text-muted">{v.date}</span> : null}</span>
                <span className="muted block text-xs">{v.detail}</span>
              </button>
            </li>
          ))}
        </ol>
      </div>

      <p className="flex items-center gap-1 text-xs text-faint">
        <span
          className="select-none"
          onPointerDown={startHold}
          onPointerUp={stopHold}
          onPointerLeave={stopHold}
          onPointerCancel={stopHold}
          onContextMenu={(e) => e.preventDefault()}
        >
          Nexus Connect. All rights reserved.
        </span>
        <button type="button" className="egg-trace h-3 w-3 rounded-full" onClick={found} aria-label={note ?? 'Build marker'} title="" />
      </p>
    </div>
  )
}
