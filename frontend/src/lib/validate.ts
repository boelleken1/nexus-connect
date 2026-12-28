export const USERNAME_RE = /^[A-Za-z0-9_.-]{3,32}$/
export const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/
export const MIN_PASSWORD = 12

export const USERNAME_RULE = 'Use 3 to 32 letters, numbers, dots, dashes or underscores. No spaces.'
export const EMAIL_RULE = 'Enter a valid email address, like name@example.com.'

export function usernameProblem(value: string): string | null {
  const v = value.trim()
  if (!v) return 'Enter a username.'
  return USERNAME_RE.test(v) ? null : USERNAME_RULE
}

export function emailProblem(value: string, required = true): string | null {
  const v = value.trim()
  if (!v) return required ? 'Enter your email address.' : null
  return EMAIL_RE.test(v) ? null : EMAIL_RULE
}

export function passwordProblem(value: string): string | null {
  if (!value) return 'Enter a password.'
  const missing = MIN_PASSWORD - value.length
  return missing > 0 ? `The password needs ${missing} more character${missing === 1 ? '' : 's'} (at least ${MIN_PASSWORD}).` : null
}
<<<<<<< HEAD

export const NAME_RULE = "Names can only contain letters, numbers, spaces and . ' _ -"

export function displayNameProblem(value: string): string | null {
  const v = value.trim()
  if (!v) return null
  return /^[\p{L}\p{M}\p{N} .'_-]+$/u.test(v) ? null : NAME_RULE
}

export function stripUnsafeName(value: string): string {
  return value.replace(/[^\p{L}\p{M}\p{N} .'_-]/gu, '')
}
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
