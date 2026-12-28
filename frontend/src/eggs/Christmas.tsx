import { useCallback, useEffect, useRef, useState } from 'react'
import { useAuth } from '../lib/auth'

const KEY = 'nexus.xmas.presents'
const GOAL = 12
const DEADLINE = new Date(2027, 0, 7).getTime()
const BIN = 4
const LEDGE_MAX = 9
const GROUND_MAX = 44
const DIGS = 3
const SURFACES = '.glass, .btn, .btn-primary, .input, .chip, .pill-nav'

interface Saved {
  total: number
  won: { at: string; name: string; serial: string } | null
}

interface Ledge {
  el: Element | null
  left: number
  top: number
  width: number
  max: number
  bins: Float32Array
}

interface Flake {
  x: number
  y: number
  vy: number
  r: number
  phase: number
}

interface Ball {
  x: number
  y: number
  r: number
  vy: number
  state: 'rolling' | 'falling' | 'resting'
  rest: number
  idle: number
}

interface Present {
  id: number
  x: number
  hits: number
  color: string
  ribbon: string
  popAt: number
  fromY: number
  done: boolean
}

function load(): Saved {
  try {
    const raw = window.localStorage.getItem(KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as Saved
      return { total: Number(parsed.total) || 0, won: parsed.won ?? null }
    }
  } catch {
    return { total: 0, won: null }
  }
  return { total: 0, won: null }
}

function save(value: Saved) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(value))
  } catch {
    return
  }
}

function serialFor(name: string, at: string): string {
  let h = 2166136261
  for (const ch of `${name}|${at}`) {
    h ^= ch.codePointAt(0) ?? 0
    h = Math.imul(h, 16777619)
  }
  return (h >>> 0).toString(16).toUpperCase().padStart(8, '0').slice(0, 6)
}

export function drawCollectible(name: string, at: string, serial: string): string {
  const c = document.createElement('canvas')
  c.width = 900
  c.height = 1200
  const g = c.getContext('2d')!
  const bg = g.createLinearGradient(0, 0, 0, 1200)
  bg.addColorStop(0, '#0f3b2c')
  bg.addColorStop(1, '#071d16')
  g.fillStyle = bg
  g.fillRect(0, 0, 900, 1200)
  g.strokeStyle = '#d9b45a'
  g.lineWidth = 6
  g.strokeRect(34, 34, 832, 1132)
  g.lineWidth = 1.5
  g.strokeRect(50, 50, 800, 1100)
  for (let i = 0; i < 90; i++) {
    const x = (i * 197) % 900
    const y = (i * 331) % 1200
    g.fillStyle = `rgba(255,255,255,${0.12 + ((i * 13) % 10) / 40})`
    g.beginPath()
    g.arc(x, y, 1.5 + ((i * 7) % 4), 0, Math.PI * 2)
    g.fill()
  }
  g.textAlign = 'center'
  g.fillStyle = '#d9b45a'
  g.font = '600 30px "Segoe UI", Arial, sans-serif'
  g.fillText('N E X U S   C O N N E C T', 450, 130)
  const globe = g.createRadialGradient(390, 410, 40, 450, 480, 290)
  globe.addColorStop(0, 'rgba(255,255,255,0.55)')
  globe.addColorStop(0.35, 'rgba(160,210,230,0.28)')
  globe.addColorStop(1, 'rgba(60,110,140,0.35)')
  g.fillStyle = globe
  g.beginPath()
  g.arc(450, 470, 270, 0, Math.PI * 2)
  g.fill()
  g.save()
  g.beginPath()
  g.arc(450, 470, 266, 0, Math.PI * 2)
  g.clip()
  g.fillStyle = '#f4f8fb'
  g.beginPath()
  g.ellipse(450, 700, 300, 120, 0, 0, Math.PI * 2)
  g.fill()
  const tree = (x: number, y: number, s: number) => {
    g.fillStyle = '#2a7a50'
    for (let k = 0; k < 3; k++) {
      g.beginPath()
      g.moveTo(x, y - 90 * s + k * 38 * s)
      g.lineTo(x - (34 + k * 16) * s, y - 20 * s + k * 38 * s - 38 * s + 38 * s)
      g.lineTo(x + (34 + k * 16) * s, y - 20 * s + k * 38 * s - 38 * s + 38 * s)
      g.closePath()
      g.fill()
    }
    g.fillStyle = '#5b3a22'
    g.fillRect(x - 7 * s, y + 52 * s, 14 * s, 24 * s)
  }
  tree(360, 560, 1.3)
  tree(540, 590, 1)
  g.fillStyle = '#c8323c'
  g.fillRect(420, 570, 70, 56)
  g.fillStyle = '#d9b45a'
  g.fillRect(450, 570, 10, 56)
  g.fillRect(420, 592, 70, 10)
  for (let i = 0; i < 60; i++) {
    g.fillStyle = 'rgba(255,255,255,0.9)'
    g.beginPath()
    g.arc(230 + ((i * 97) % 440), 230 + ((i * 53) % 420), 2.5 + (i % 3), 0, Math.PI * 2)
    g.fill()
  }
  g.restore()
  g.strokeStyle = 'rgba(255,255,255,0.55)'
  g.lineWidth = 5
  g.beginPath()
  g.arc(450, 470, 270, 0, Math.PI * 2)
  g.stroke()
  const base = g.createLinearGradient(0, 700, 0, 800)
  base.addColorStop(0, '#e6c36a')
  base.addColorStop(1, '#8a6a22')
  g.fillStyle = base
  g.beginPath()
  g.moveTo(260, 735)
  g.lineTo(640, 735)
  g.lineTo(690, 820)
  g.lineTo(210, 820)
  g.closePath()
  g.fill()
  g.fillStyle = '#c8323c'
  g.fillRect(210, 820, 480, 34)
  g.fillStyle = '#ffffff'
  g.font = '300 64px "Segoe UI", Arial, sans-serif'
  g.fillText('Frostbound Snow Globe', 450, 960)
  g.fillStyle = '#d9b45a'
  g.font = '600 26px "Segoe UI", Arial, sans-serif'
  g.fillText('LIMITED EDITION  ·  WINTER 2026', 450, 1010)
  g.fillStyle = 'rgba(255,255,255,0.85)'
  g.font = '300 30px "Segoe UI", Arial, sans-serif'
  g.fillText(`Awarded to ${name}`, 450, 1074)
  g.fillStyle = 'rgba(255,255,255,0.6)'
  g.font = '22px "Segoe UI", Arial, sans-serif'
  g.fillText(`${at}  ·  No. ${serial}`, 450, 1118)
  return c.toDataURL('image/png')
}

function Sack({ size = 56 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <path d="M22 16c-6 6-14 16-14 30 0 8 8 14 24 14s24-6 24-14c0-14-8-24-14-30z" fill="#a3262f" />
      <path d="M22 16c-6 6-14 16-14 30 0 8 8 14 24 14s24-6 24-14c0-14-8-24-14-30z" fill="url(#sack)" opacity="0.5" />
      <path d="M20 17c4 4 20 4 24 0l-2-6c-4 3-16 3-20 0z" fill="#7c1b22" />
      <rect x="19" y="15" width="26" height="5" rx="2.5" fill="#d9b45a" />
      <path d="M26 15c-3-6-2-10 2-9 3 1 3 5 4 9M38 15c3-6 2-10-2-9-3 1-3 5-4 9" fill="none" stroke="#d9b45a" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M16 44c4 5 12 8 16 8" fill="none" stroke="#fff" strokeOpacity="0.35" strokeWidth="2" strokeLinecap="round" />
      <defs>
        <linearGradient id="sack" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.6" />
          <stop offset="1" stopColor="#000" stopOpacity="0.3" />
        </linearGradient>
      </defs>
    </svg>
  )
}

const COLORS: [string, string][] = [
  ['#c8323c', '#f1d77a'],
  ['#2a7a50', '#f4e6b8'],
  ['#3a6fc0', '#ffffff'],
  ['#e6b84a', '#c8323c'],
  ['#8a4bc0', '#f1d77a'],
]

export function ChristmasWorld() {
  const { user } = useAuth()
  const canvas = useRef<HTMLCanvasElement | null>(null)
  const bagRef = useRef<HTMLButtonElement | null>(null)
  const [saved, setSaved] = useState<Saved>(() => load())
  const [open, setOpen] = useState(false)
  const [bump, setBump] = useState(0)
  const [card, setCard] = useState<string | null>(null)
  const savedRef = useRef(saved)
  const nameRef = useRef('')
  nameRef.current = user?.displayName || user?.username || 'Friend'

  const collect = useCallback(() => {
    const prev = savedRef.current
    const total = prev.total + 1
    let won = prev.won
    if (!won && total >= GOAL && Date.now() < DEADLINE) {
      const at = new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })
      won = { at, name: nameRef.current, serial: serialFor(nameRef.current, at) }
      setOpen(true)
    }
    const next = { total, won }
    savedRef.current = next
    save(next)
    setSaved(next)
    setBump((b) => b + 1)
  }, [])

  useEffect(() => {
    if (saved.won) setCard(drawCollectible(saved.won.name, saved.won.at, saved.won.serial))
  }, [saved.won])

  useEffect(() => {
    const cv = canvas.current
    if (!cv) return
    const g = cv.getContext('2d')
    if (!g) return
    let w = window.innerWidth
    let h = window.innerHeight
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const resize = () => {
      w = window.innerWidth
      h = window.innerHeight
      cv.width = Math.floor(w * dpr)
      cv.height = Math.floor(h * dpr)
      cv.style.width = `${w}px`
      cv.style.height = `${h}px`
      g.setTransform(dpr, 0, 0, dpr, 0, 0)
    }
    resize()

    const ground: Ledge = { el: null, left: 0, top: h, width: w, max: GROUND_MAX, bins: new Float32Array(Math.ceil(w / BIN) + 1) }
    for (let i = 0; i < ground.bins.length; i++) ground.bins[i] = 10 + Math.sin(i * 0.11) * 3 + Math.sin(i * 0.037) * 3
    const ledges = new Map<Element, Ledge>()
    const flakes: Flake[] = []
    const count = w < 700 ? 70 : 130
    for (let i = 0; i < count; i++) flakes.push({ x: Math.random() * w, y: Math.random() * h, vy: 0.6 + Math.random() * 1.1, r: 1 + Math.random() * 2.2, phase: Math.random() * 6 })
    const balls: Ball[] = []
    const presents: Present[] = []
    let nextId = 1
    const pointer = { x: -100, y: -100, px: -100, py: -100 }
    let lastRefresh = 0
    let raf = 0
    let alive = true

    const refresh = () => {
      const seen = new Set<Element>()
      document.querySelectorAll(SURFACES).forEach((el) => {
        if (ledges.size > 90 && !ledges.has(el)) return
        const r = el.getBoundingClientRect()
        if (r.width < 40 || r.top < 8 || r.top > h - 30 || r.left > w || r.right < 0) return
        if (getComputedStyle(el).visibility === 'hidden') return
        seen.add(el)
        const need = Math.ceil(r.width / BIN) + 1
        let ledge = ledges.get(el)
        if (!ledge) {
          ledge = { el, left: r.left, top: r.top, width: r.width, max: LEDGE_MAX, bins: new Float32Array(need) }
          ledges.set(el, ledge)
        } else if (ledge.bins.length !== need) {
          const bins = new Float32Array(need)
          bins.set(ledge.bins.subarray(0, Math.min(need, ledge.bins.length)))
          ledge.bins = bins
        }
        ledge.left = r.left
        ledge.top = r.top
        ledge.width = r.width
      })
      ledges.forEach((_, el) => {
        if (!seen.has(el)) ledges.delete(el)
      })
      ground.top = h
      ground.width = w
    }

    const heightAt = (l: Ledge, x: number) => {
      const i = Math.floor((x - l.left) / BIN)
      return i < 0 || i >= l.bins.length ? -1 : l.bins[i]
    }

    const spill = (l: Ledge, i: number) => {
      for (let n = 0; n < 4; n++) {
        const a = i > 0 ? l.bins[i] - l.bins[i - 1] : 0
        const b = i < l.bins.length - 1 ? l.bins[i] - l.bins[i + 1] : 0
        if (a > 2.2 && a >= b) {
          l.bins[i] -= 0.5
          l.bins[i - 1] += 0.5
          i -= 1
        } else if (b > 2.2) {
          l.bins[i] -= 0.5
          l.bins[i + 1] += 0.5
          i += 1
        } else break
      }
    }

    const dig = (l: Ledge, x: number, radius: number, amount: number, floor = 0) => {
      let removed = 0
      const from = Math.max(0, Math.floor((x - radius - l.left) / BIN))
      const to = Math.min(l.bins.length - 1, Math.ceil((x + radius - l.left) / BIN))
      for (let i = from; i <= to; i++) {
        const take = Math.min(amount, Math.max(0, l.bins[i] - floor))
        l.bins[i] -= take
        removed += take
      }
      return removed
    }

    const spawnPresent = () => {
      const alive = presents.filter((p) => !p.done).length
      if (alive >= 4) return
      for (let tries = 0; tries < 12; tries++) {
        const x = 60 + Math.random() * Math.max(100, w - 240)
        if (presents.some((p) => !p.done && Math.abs(p.x - x) < 90)) continue
        const [color, ribbon] = COLORS[Math.floor(Math.random() * COLORS.length)]
        presents.push({ id: nextId++, x, hits: 0, color, ribbon, popAt: 0, fromY: 0, done: false })
        const c = Math.floor(x / BIN)
        for (let i = Math.max(0, c - 9); i <= Math.min(ground.bins.length - 1, c + 9); i++) {
          const fall = 1 - Math.abs(i - c) / 10
          ground.bins[i] = Math.max(ground.bins[i], 14 + 28 * fall)
        }
        return
      }
    }
    for (let i = 0; i < 3; i++) spawnPresent()
    const respawn = window.setInterval(spawnPresent, 15000)

    const onMove = (e: PointerEvent) => {
      pointer.x = e.clientX
      pointer.y = e.clientY
    }
    const onClick = (e: MouseEvent) => {
      const t = e.target as Element | null
      if (t && t.closest('button, a, input, textarea, select, [role=dialog]')) return
      for (const p of presents) {
        if (p.done || p.popAt) continue
        if (Math.abs(e.clientX - p.x) < 34 && e.clientY > h - 78) {
          p.hits += 1
          const c = Math.floor(p.x / BIN)
          for (let i = Math.max(0, c - 9); i <= Math.min(ground.bins.length - 1, c + 9); i++) {
            ground.bins[i] = Math.max(8, ground.bins[i] - (30 / DIGS) * (1 - Math.abs(i - c) / 12))
          }
          for (let k = 0; k < 10; k++) flakes.push({ x: p.x + (Math.random() - 0.5) * 50, y: h - 40 - Math.random() * 20, vy: -1 - Math.random() * 1.6, r: 1.5 + Math.random() * 1.5, phase: Math.random() * 6 })
          if (p.hits >= DIGS) {
            p.popAt = performance.now()
            p.fromY = h - 24
          }
          break
        }
      }
    }
    window.addEventListener('pointermove', onMove, { passive: true })
    window.addEventListener('click', onClick)
    window.addEventListener('resize', resize)

    const allLedges = () => [ground, ...ledges.values()]

    const surfaceY = (l: Ledge, x: number) => {
      const hh = Math.max(0, heightAt(l, x))
      return l === ground ? h - hh : l.top - hh
    }

    const frame = (now: number) => {
      if (!alive) return
      if (now - lastRefresh > 350) {
        lastRefresh = now
        refresh()
      }
      g.clearRect(0, 0, w, h)
      const list = allLedges()

      for (const f of flakes) {
        const prev = f.y
        f.y += f.vy
        f.x += Math.sin(now / 900 + f.phase) * 0.4
        if (f.vy < 0) {
          f.vy += 0.08
          if (f.vy > -0.1) f.vy = 0.8
          continue
        }
        let landed = false
        for (const l of list) {
          if (f.x < l.left || f.x > l.left + l.width) continue
          const i = Math.floor((f.x - l.left) / BIN)
          if (i < 0 || i >= l.bins.length) continue
          const top = l === ground ? h - l.bins[i] : l.top - l.bins[i]
          if (prev <= top && f.y >= top) {
            if (l.bins[i] < l.max) {
              l.bins[i] += l === ground ? 0.3 : 0.45
              spill(l, i)
            }
            landed = true
            break
          }
        }
        if (landed || f.y > h + 4) {
          f.y = -6
          f.x = Math.random() * w
          f.vy = 0.6 + Math.random() * 1.1
        }
      }

      const px = pointer.x
      const py = pointer.y
      const moved = Math.hypot(px - pointer.px, py - pointer.py)
      pointer.px = px
      pointer.py = py
      let touching: Ledge | null = null
      for (const l of list) {
        if (px < l.left || px > l.left + l.width) continue
        const hh = heightAt(l, px)
        if (hh < 1.5) continue
        const top = l === ground ? h - hh : l.top - hh
        const base = l === ground ? h : l.top
        if (py > top - 26 && py < base + 6) {
          touching = l
          break
        }
      }
      let rolling = balls.find((b) => b.state === 'rolling')
      if (touching && moved > 1.2) {
        if (!rolling) {
          rolling = { x: px, y: py, r: 6, vy: 0, state: 'rolling', rest: 0, idle: 0 }
          balls.push(rolling)
        }
        rolling.idle = 0
        const got = dig(touching, px, rolling.r + 6, 0.8)
        rolling.r = Math.min(30, rolling.r + got * 0.012)
      } else if (rolling) {
        rolling.idle += 1
      }
      if (rolling) {
        rolling.x += (px - rolling.x) * 0.35
        rolling.y += (py - rolling.y) * 0.35
        if (rolling.idle > 28) {
          rolling.state = 'falling'
          if (rolling.r < 8) balls.splice(balls.indexOf(rolling), 1)
        }
      }
      for (const b of balls) {
        if (b.state === 'falling') {
          b.vy += 0.5
          b.y += b.vy
          let floor = h
          for (const l of list) {
            if (b.x >= l.left && b.x <= l.left + l.width) {
              const s = surfaceY(l, b.x)
              if (s >= b.y - b.r && s < floor) floor = s
            }
          }
          if (b.y + b.r >= floor) {
            b.y = floor - b.r + 3
            b.state = 'resting'
            b.rest = now
          }
        }
      }
      for (let i = balls.length - 1; i >= 0; i--) {
        if (balls[i].state === 'resting' && now - balls[i].rest > 9000) balls.splice(i, 1)
      }

      for (const p of presents) {
        if (p.done) continue
        if (!p.popAt) {
          g.fillStyle = p.color
          g.fillRect(p.x - 17, h - 34, 34, 30)
          g.fillStyle = p.ribbon
          g.fillRect(p.x - 3, h - 34, 6, 30)
        }
      }

      for (const l of list) {
        let any = false
        for (let i = 0; i < l.bins.length; i++) {
          if (l.bins[i] > 0.4) {
            any = true
            break
          }
        }
        if (!any) continue
        g.beginPath()
        const baseY = l === ground ? h : l.top
        g.moveTo(l.left, baseY)
        for (let i = 0; i < l.bins.length; i++) {
          const x = Math.min(l.left + i * BIN, l.left + l.width)
          const hh = (l.bins[i - 1] ?? l.bins[i]) * 0.25 + l.bins[i] * 0.5 + (l.bins[i + 1] ?? l.bins[i]) * 0.25
          g.lineTo(x, baseY - hh)
        }
        g.lineTo(l.left + l.width, baseY)
        g.closePath()
        g.fillStyle = l === ground ? '#f7fbff' : '#ffffff'
        g.shadowColor = 'rgba(120, 170, 210, 0.45)'
        g.shadowBlur = 6
        g.fill()
        g.shadowBlur = 0
      }

      for (const p of presents) {
        if (p.done) continue
        if (!p.popAt) {
          const c = Math.floor(p.x / BIN)
          const top = h - (ground.bins[c] ?? 0)
          if (top < h - 28) {
            g.fillStyle = p.ribbon
            g.beginPath()
            g.ellipse(p.x - 6, top - 1, 7, 4, -0.5, 0, Math.PI * 2)
            g.ellipse(p.x + 6, top - 1, 7, 4, 0.5, 0, Math.PI * 2)
            g.fill()
            const tw = 0.5 + 0.5 * Math.sin(now / 260 + p.id)
            g.fillStyle = `rgba(255, 244, 200, ${0.35 + tw * 0.6})`
            g.beginPath()
            g.arc(p.x + 14, top - 12 - tw * 3, 1.6 + tw * 1.4, 0, Math.PI * 2)
            g.fill()
          }
        } else {
          const t = Math.min(1, (now - p.popAt) / 900)
          const bag = bagRef.current?.getBoundingClientRect()
          const tx = bag ? bag.left + bag.width / 2 : w - 50
          const ty = bag ? bag.top + bag.height / 2 : h - 50
          const e = t < 0.35 ? 0 : (t - 0.35) / 0.65
          const arc = t < 0.35 ? -Math.sin((t / 0.35) * Math.PI * 0.5) * 46 : -46 + e * 46
          const x = p.x + (tx - p.x) * e * e
          const y = p.fromY + (ty - p.fromY) * e * e + arc * (1 - e)
          const s = 1 - e * 0.6
          g.save()
          g.translate(x, y)
          g.rotate(e * 0.8)
          g.scale(s, s)
          g.fillStyle = p.color
          g.fillRect(-17, -15, 34, 30)
          g.fillStyle = p.ribbon
          g.fillRect(-3, -15, 6, 30)
          g.fillRect(-17, -3, 34, 6)
          g.restore()
          if (t >= 1) {
            p.done = true
            collect()
            window.setTimeout(spawnPresent, 4000)
          }
        }
      }

      for (const f of flakes) {
        g.fillStyle = 'rgba(255,255,255,0.92)'
        g.beginPath()
        g.arc(f.x, f.y, f.r, 0, Math.PI * 2)
        g.fill()
      }

      for (const b of balls) {
        const grad = g.createRadialGradient(b.x - b.r * 0.35, b.y - b.r * 0.4, b.r * 0.1, b.x, b.y, b.r)
        grad.addColorStop(0, '#ffffff')
        grad.addColorStop(1, '#bcd3e6')
        g.fillStyle = grad
        g.beginPath()
        g.arc(b.x, b.y, b.r, 0, Math.PI * 2)
        g.fill()
      }
      raf = requestAnimationFrame(frame)
    }
    refresh()
    raf = requestAnimationFrame(frame)
    return () => {
      alive = false
      cancelAnimationFrame(raf)
      window.clearInterval(respawn)
      window.removeEventListener('pointermove', onMove)
      window.removeEventListener('click', onClick)
      window.removeEventListener('resize', resize)
    }
  }, [collect])

  const left = Math.max(0, GOAL - saved.total)
  const download = () => {
    if (!card || !saved.won) return
    const a = document.createElement('a')
    a.href = card
    a.download = `nexus-frostbound-snow-globe-${saved.won.serial}.png`
    a.click()
  }

  return (
    <>
      <canvas ref={canvas} className="pointer-events-none fixed inset-0 z-[45]" aria-hidden="true" />
      <div className="fixed bottom-4 right-4 z-[56] flex flex-col items-end gap-2">
        {open && (
          <div className="glass w-72 space-y-3 p-4 text-sm" style={{ animation: 'pop 0.35s cubic-bezier(.2,1.2,.3,1) both' }} role="dialog" aria-label="Santa's bag">
            <p className="font-medium text-fg">Santa&apos;s bag</p>
            <p className="muted">
              {saved.total} {saved.total === 1 ? 'present' : 'presents'} collected. Dig through the snow at the bottom of the page: click a buried present {DIGS} times to pull it out.
            </p>
            {saved.won ? (
              <div className="space-y-2">
                {card && <img src={card} alt="Frostbound Snow Globe, limited edition collectible" className="w-full rounded-xl border border-edge/20" />}
                <button className="btn-primary w-full" onClick={download}>Save your Snow Globe</button>
              </div>
            ) : Date.now() >= DEADLINE ? (
              <p className="muted">The Winter 2026 limited edition has ended. Presents still count for fun.</p>
            ) : (
              <>
                <div className="h-2 overflow-hidden rounded-full bg-surface/20">
                  <div className="h-full rounded-full bg-brand transition-all duration-500" style={{ width: `${Math.min(100, (saved.total / GOAL) * 100)}%` }} />
                </div>
                <p className="muted text-xs">{left} more for the limited edition Frostbound Snow Globe. It can be won until 6 January 2027.</p>
              </>
            )}
          </div>
        )}
        <button
          ref={bagRef}
          type="button"
          onClick={() => setOpen((o) => !o)}
          className="relative flex h-16 w-16 items-center justify-center rounded-full transition-transform duration-200 hover:-translate-y-1 active:scale-95"
          style={{ animation: bump ? 'pop 0.45s cubic-bezier(.2,1.4,.3,1)' : undefined }}
          key={bump}
          aria-label={`Santa's bag, ${saved.total} ${saved.total === 1 ? 'present' : 'presents'}`}
        >
          <Sack size={60} />
          <span className="absolute -right-1 -top-1 flex h-6 min-w-6 items-center justify-center rounded-full bg-[#d9b45a] px-1.5 text-xs font-semibold text-[#3a2a06]">{saved.total}</span>
        </button>
      </div>
    </>
  )
}
