import { ChristmasWorld } from './Christmas'
import { useEffect, useRef } from 'react'
import { useLive } from '../lib/live'
import { useEggs } from './store'

const GLYPHS = 'ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿ0123456789NEXUS'

export function MatrixRain({ subtle = false }: { subtle?: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current
    if (!canvas) return
    const g = canvas.getContext('2d')
    if (!g) return
    const size = 16
    let drops: number[] = []
    let raf = 0
    let last = 0
    const resize = () => {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
      drops = Array.from({ length: Math.ceil(canvas.width / size) }, () => Math.random() * -40)
    }
    resize()
    window.addEventListener('resize', resize)
    const frame = (t: number) => {
      raf = requestAnimationFrame(frame)
      if (document.hidden || t - last < 55) return
      last = t
      g.fillStyle = 'rgba(0, 12, 6, 0.14)'
      g.fillRect(0, 0, canvas.width, canvas.height)
      g.font = `${size}px "IBM Plex Mono", monospace`
      drops.forEach((y, i) => {
        g.fillStyle = Math.random() > 0.96 ? '#d6ffe6' : '#18e06a'
        g.fillText(GLYPHS[Math.floor(Math.random() * GLYPHS.length)], i * size, y * size)
        drops[i] = y * size > canvas.height && Math.random() > 0.975 ? 0 : y + 1
      })
    }
    raf = requestAnimationFrame(frame)
    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', resize)
    }
  }, [])
  return <canvas ref={ref} className={`pointer-events-none fixed inset-0 h-full w-full ${subtle ? 'z-0 opacity-[0.16]' : 'z-[1]'}`} aria-hidden="true" />
}

function Snow() {
  const flakes = Array.from({ length: 34 }, (_, i) => i)
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      {flakes.map((i) => (
        <span
          key={i}
          className="snowflake"
          style={{ left: `${(i * 29) % 100}%`, animationDuration: `${9 + (i % 7) * 2}s`, animationDelay: `${-(i % 11) * 1.3}s`, width: `${3 + (i % 3) * 2}px`, height: `${3 + (i % 3) * 2}px`, opacity: 0.35 + (i % 4) * 0.12 }}
        />
      ))}
    </div>
  )
}

export function SkinFx() {
  const { skin } = useEggs()
  const { settings } = useLive()
  const reduced = settings.appearance.reducedMotion || (typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  if (reduced) return null
  if (skin === 'christmas') return <ChristmasWorld />
  if (skin === 'matrix') return <MatrixRain subtle />
  return null
}
