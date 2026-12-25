export interface Streak {
  hit: () => boolean
  reset: () => void
}

export function createStreak(needed: number, gapMs = 1800, now: () => number = () => performance.now()): Streak {
  let count = 0
  let last = 0
  return {
    hit() {
      const t = now()
      if (count > 0 && t - last > gapMs) count = 0
      count += 1
      last = t
      if (count >= needed) {
        count = 0
        return true
      }
      return false
    },
    reset() {
      count = 0
    },
  }
}

export function createSequence(sequence: string[]) {
  let index = 0
  return {
    push(token: string): boolean {
      if (token === sequence[index]) {
        index += 1
      } else {
        index = token === sequence[0] ? 1 : 0
      }
      if (index >= sequence.length) {
        index = 0
        return true
      }
      return false
    },
    reset() {
      index = 0
    },
  }
}

export const KONAMI = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a']
export const MATRIX_COMBOS = ['KeyN', 'KeyE', 'KeyO']

export function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null
  if (!el || !el.tagName) return false
  const tag = el.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable
}

export interface KeyLike {
  key: string
  code: string
  altKey: boolean
  shiftKey: boolean
  ctrlKey: boolean
  metaKey: boolean
  repeat: boolean
}

export function createKeyDetector(onFound: (id: string) => void) {
  const retro = createSequence([...'retro'])
  const dev = createSequence([...'dev'])
  const konami = createSequence(KONAMI)
  const matrix = createSequence(MATRIX_COMBOS)
  return (e: KeyLike) => {
    if (e.repeat || e.ctrlKey || e.metaKey) return
    if (/^(Alt|Shift|Control|Meta)(Left|Right)$/.test(e.code)) return
    if (e.altKey && e.shiftKey) {
      if (MATRIX_COMBOS.includes(e.code)) {
        if (matrix.push(e.code)) onFound('the_matrix')
      } else {
        matrix.reset()
      }
      return
    }
    if (e.altKey) return
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key
    if (konami.push(key)) onFound('konami_secret')
    if (key.length === 1) {
      if (retro.push(key)) onFound('retro_revival')
      if (dev.push(key)) onFound('developers_access')
    } else if (key !== 'Shift') {
      retro.reset()
      dev.reset()
    }
  }
}
