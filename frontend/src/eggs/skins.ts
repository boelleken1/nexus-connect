const KEY = 'nexus.skin'

export function storedSkin(): string {
  try {
    return window.localStorage.getItem(KEY) || 'normal'
  } catch {
    return 'normal'
  }
}

export function applySkin(skin: string) {
  const root = document.documentElement
  if (!skin || skin === 'normal') root.removeAttribute('data-skin')
  else root.setAttribute('data-skin', skin)
  try {
    window.localStorage.setItem(KEY, skin || 'normal')
  } catch {
    return
  }
}
