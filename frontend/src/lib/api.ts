const KEY = 'nexus.token'

export const tokenStore = {
  get: () => sessionStorage.getItem(KEY),
  set: (t: string) => sessionStorage.setItem(KEY, t),
  clear: () => sessionStorage.removeItem(KEY),
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

let onUnauthorized: (() => void) | null = null
export const setUnauthorizedHandler = (fn: (() => void) | null) => {
  onUnauthorized = fn
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const token = tokenStore.get()
  const headers: Record<string, string> = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  let res: Response
  try {
    res = await fetch(path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
  } catch {
    throw new ApiError(0, 'Cannot reach the Nexus Connect backend')
  }
  if (res.status === 401 && token) onUnauthorized?.()
  if (!res.ok) {
    let detail = res.statusText || 'Request failed'
    try {
      const j = await res.json()
      if (typeof j.detail === 'string') detail = j.detail
      else if (Array.isArray(j.detail)) detail = j.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      detail = res.statusText || 'Request failed'
    }
    throw new ApiError(res.status, detail)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export const api = {
  get: <T,>(p: string) => request<T>('GET', p),
  post: <T,>(p: string, b?: unknown) => request<T>('POST', p, b ?? {}),
  patch: <T,>(p: string, b: unknown) => request<T>('PATCH', p, b),
  put: <T,>(p: string, b: unknown) => request<T>('PUT', p, b),
  del: <T,>(p: string) => request<T>('DELETE', p),
}

export const errText = (e: unknown) => (e instanceof Error ? e.message : 'The request failed. Check your connection and try again.')

export const IN_APP = typeof navigator !== 'undefined' && navigator.userAgent.includes('NexusConnectApp/')

export const friendly = (e: unknown) => {
  const text = errText(e)
  if (text === 'app_required') return 'Open Nexus Connect in the desktop app. Only the owner can use it in a browser.'
  if (text === 'email_not_verified') return 'Confirm your email first. Enter the code we sent you.'
  return text
}
