import { useSyncExternalStore } from 'react'

export type ThemeChoice = 'system' | 'light' | 'dark'

const KEY = 'nexus.theme'

export function storedTheme(): ThemeChoice {
  try {
    const v = window.localStorage.getItem(KEY)
    return v === 'light' || v === 'dark' ? v : 'system'
  } catch {
    return 'system'
  }
}

export function applyTheme(choice: ThemeChoice) {
  const root = document.documentElement
  if (choice === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', choice)
  try {
    if (choice === 'system') window.localStorage.removeItem(KEY)
    else window.localStorage.setItem(KEY, choice)
  } catch {
    return
  }
  const dark = choice === 'dark' || (choice === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
<<<<<<< HEAD
  root.setAttribute('data-mode', dark ? 'dark' : 'light')
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#16022f' : '#f2eafc')
}

export function isDark(choice: ThemeChoice): boolean {
  return choice === 'dark' || (choice === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
}

let current: ThemeChoice = typeof window === 'undefined' ? 'system' : storedTheme()
const listeners = new Set<() => void>()

export function setTheme(choice: ThemeChoice) {
  current = choice
  applyTheme(choice)
  listeners.forEach((l) => l())
}

export function useTheme(): [ThemeChoice, (c: ThemeChoice) => void, boolean] {
  const choice = useSyncExternalStore(
    (cb) => {
      listeners.add(cb)
      return () => listeners.delete(cb)
    },
    () => current,
  )
  return [choice, setTheme, isDark(choice)]
}
<<<<<<< HEAD

if (typeof window !== 'undefined') {
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if (storedTheme() === 'system') applyTheme('system')
  })
}
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
