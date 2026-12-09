import { FormEvent, useCallback, useEffect, useRef, useState } from 'react'
import { Discord, Google, Loader2, Microsoft } from '../lib/icons'
import { api, errText, friendly } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { mountGoogle, oauthRedirect } from '../lib/sso'
import type { AuthProviders, Role, SsoProvider, UpdateInfo, User } from '../lib/types'
import { ErrorBox, Modal, Notice, Panel, PasswordInput, Toggle, fmt, timeAgo } from '../lib/ui'

const ROLES: Role[] = ['viewer', 'broadcaster', 'admin', 'owner']
const RANK: Record<Role, number> = { viewer: 0, broadcaster: 1, admin: 2, owner: 3 }

const ROLE_HINT: Record<Role, string> = {
  viewer: 'Can look at broadcasts and history',
  broadcaster: 'Can also run broadcasts',
  admin: 'Can also manage viewers and broadcasters',
  owner: 'Full control, including settings and other owners',
}

function Field({ id, label, hint, children }: { id: string; label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1 block text-sm text-zinc-300">{label}</label>
      {children}
      {hint && <p className="muted mt-1 text-xs">{hint}</p>}
    </div>
  )
}

function Saved({ text }: { text: string | null }) {
  return text ? <p className="text-sm text-emerald-300" role="status">{text}</p> : null
}

function PasswordForm() {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setDone(null)
    if (next !== confirm) {
      setError('The new passwords do not match')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/auth/password', { currentPassword: current, newPassword: next })
      setCurrent('')
      setNext('')
      setConfirm('')
      setDone('Password changed.')
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="cp" label="Current password"><PasswordInput id="cp" autoComplete="current-password" value={current} onChange={setCurrent} /></Field>
      <Field id="np" label="New password" hint="At least 12 characters."><PasswordInput id="np" autoComplete="new-password" minLength={12} value={next} onChange={setNext} /></Field>
      <Field id="np2" label="Repeat new password"><PasswordInput id="np2" autoComplete="new-password" value={confirm} onChange={setConfirm} /></Field>
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Change password</button>
    </form>
  )
}

function Linked({ providers }: { providers: AuthProviders | null }) {
  const { user, setUser } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<SsoProvider | null>(null)
  const googleEl = useRef<HTMLDivElement>(null)
  const linked = user?.providers ?? []
  const googleId = providers?.google?.clientId
  const hasGoogle = linked.includes('google')

  useEffect(() => {
    const el = googleEl.current
    if (!googleId || !el || hasGoogle) return
    let alive = true
    mountGoogle(el, googleId, (idToken, nonce) => {
      api
        .post<User>('/api/auth/sso/link', { provider: 'google', idToken, nonce })
        .then((u) => alive && setUser(u))
        .catch((e) => alive && setError(friendly(e)))
    }).catch((e) => alive && setError(friendly(e)))
    return () => {
      alive = false
    }
  }, [googleId, hasGoogle, setUser])

  const unlink = async (p: SsoProvider) => {
    setBusy(p)
    setError(null)
    try {
      await api.del(`/api/auth/sso/${p}`)
      setUser(await api.get<User>('/api/auth/me'))
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  const link = async (p: 'microsoft' | 'discord') => {
    setBusy(p)
    setError(null)
    try {
      await oauthRedirect(p, 'link')
    } catch (err) {
      setError(friendly(err))
      setBusy(null)
    }
  }

  const row = (p: SsoProvider, label: string, icon: JSX.Element, available: boolean, action: JSX.Element) => (
    <div key={p} className="flex flex-wrap items-center justify-between gap-3 py-2">
      <span className="flex min-w-0 items-center gap-2 text-sm text-zinc-100">{icon}<span className="min-w-0 break-words">{label}</span></span>
      {linked.includes(p) ? (
        <button className="btn" disabled={busy === p} onClick={() => void unlink(p)}>Unlink</button>
      ) : available ? (
        action
      ) : (
        <span className="muted text-xs">Not set up</span>
      )}
    </div>
  )

  return (
    <div className="divide-y divide-white/10">
      {error && <ErrorBox message={error} />}
      {row('google', 'Google', <Google size={16} />, Boolean(googleId), <div ref={googleEl} className="min-h-[44px] w-[220px] max-w-full overflow-hidden" />)}
      {row('microsoft', 'Microsoft', <Microsoft size={16} />, Boolean(providers?.microsoft), <button className="btn" disabled={busy !== null} onClick={() => void link('microsoft')}>Link</button>)}
      {row('discord', 'Discord', <Discord size={16} />, Boolean(providers?.discord), <button className="btn" disabled={busy !== null} onClick={() => void link('discord')}>Link</button>)}
    </div>
  )
}

interface SsoView {
  googleClientId: string | null
  allowSignup: boolean
  discordClientId: string | null
  discordRedirectUri: string | null
  discordSecretSet: boolean
  microsoftClientId: string | null
  microsoftRedirectUri: string | null
  microsoftSecretSet: boolean
}

function SignInSettings() {
  const [view, setView] = useState<SsoView | null>(null)
  const [form, setForm] = useState({ google: '', allow: false, dId: '', dSecret: '', dRedirect: '', mId: '', mSecret: '', mRedirect: '' })
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    const v = await api.get<SsoView>('/api/admin/sso')
    setView(v)
    setForm({
      google: v.googleClientId ?? '',
      allow: v.allowSignup,
      dId: v.discordClientId ?? '',
      dSecret: '',
      dRedirect: v.discordRedirectUri ?? '',
      mId: v.microsoftClientId ?? '',
      mSecret: '',
      mRedirect: v.microsoftRedirectUri ?? '',
    })
  }, [])

  useEffect(() => {
    load().catch((e) => setError(friendly(e)))
  }, [load])

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setDone(null)
    const body: Record<string, unknown> = {
      googleClientId: form.google.trim() || null,
      allowSignup: form.allow,
      discordClientId: form.dId.trim() || null,
      discordRedirectUri: form.dRedirect.trim() || null,
      microsoftClientId: form.mId.trim() || null,
      microsoftRedirectUri: form.mRedirect.trim() || null,
    }
    if (form.dSecret) body.discordClientSecret = form.dSecret
    if (form.mSecret) body.microsoftClientSecret = form.mSecret
    try {
      await api.put('/api/admin/sso', body)
      await load()
      setDone('Saved. These settings stay on this server.')
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm((f) => ({ ...f, [k]: e.target.value }))

  if (!view) return error ? <ErrorBox message={error} /> : <p className="muted">Loading</p>

  return (
    <form onSubmit={submit} className="space-y-4">
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="g" label="Google client ID"><input id="g" className="input" value={form.google} onChange={set('google')} maxLength={200} /></Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field id="mi" label="Microsoft client ID"><input id="mi" className="input" value={form.mId} onChange={set('mId')} maxLength={200} /></Field>
        <Field id="ms" label="Microsoft secret" hint={view.microsoftSecretSet ? 'A secret is saved. Leave empty to keep it.' : undefined}><PasswordInput id="ms" autoComplete="off" required={false} value={form.mSecret} onChange={(v) => setForm((f) => ({ ...f, mSecret: v }))} /></Field>
      </div>
      <Field id="mr" label="Microsoft redirect URL" hint="Must be exactly the same as in the Microsoft app registration."><input id="mr" className="input" value={form.mRedirect} onChange={set('mRedirect')} maxLength={300} /></Field>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field id="di" label="Discord client ID"><input id="di" className="input" value={form.dId} onChange={set('dId')} maxLength={200} /></Field>
        <Field id="ds" label="Discord secret" hint={view.discordSecretSet ? 'A secret is saved. Leave empty to keep it.' : undefined}><PasswordInput id="ds" autoComplete="off" required={false} value={form.dSecret} onChange={(v) => setForm((f) => ({ ...f, dSecret: v }))} /></Field>
      </div>
      <Field id="dr" label="Discord redirect URL"><input id="dr" className="input" value={form.dRedirect} onChange={set('dRedirect')} maxLength={300} /></Field>
      <Toggle checked={form.allow} onChange={(v) => setForm((f) => ({ ...f, allow: v }))} label="Let new people create an account" hint="New accounts start as viewers. Email sign-up also needs email set up." />
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Save</button>
    </form>
  )
}

interface MailView {
  host: string | null
  port: number
  user: string | null
  sender: string | null
  tls: boolean
  passwordSet: boolean
  ready: boolean
}

function MailSettings() {
  const { user } = useAuth()
  const [view, setView] = useState<MailView | null>(null)
  const [form, setForm] = useState({ host: '', port: '587', user: '', password: '', sender: '', tls: true })
  const [to, setTo] = useState(user?.email ?? '')
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const [busy, setBusy] = useState<'save' | 'test' | null>(null)

  const load = useCallback(async () => {
    const v = await api.get<MailView>('/api/admin/mail')
    setView(v)
    setForm({ host: v.host ?? '', port: String(v.port), user: v.user ?? '', password: '', sender: v.sender ?? '', tls: v.tls })
  }, [])

  useEffect(() => {
    load().catch((e) => setError(friendly(e)))
  }, [load])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setBusy('save')
    setError(null)
    setDone(null)
    const body: Record<string, unknown> = {
      host: form.host.trim() || null,
      port: Number(form.port) || 587,
      user: form.user.trim() || null,
      sender: form.sender.trim() || null,
      tls: form.tls,
    }
    if (form.password) body.password = form.password
    try {
      await api.put('/api/admin/mail', body)
      await load()
      setDone('Saved.')
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  const test = async () => {
    setBusy('test')
    setError(null)
    setDone(null)
    try {
      const r = await api.post<{ detail: string }>('/api/admin/mail/test', { to: to.trim() })
      setDone(r.detail)
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(null)
    }
  }

  if (!view) return error ? <ErrorBox message={error} /> : <p className="muted">Loading</p>

  return (
    <form onSubmit={save} className="space-y-4">
      <p className="muted">Used to send the 6-digit code when someone signs up with email.</p>
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <div className="grid gap-3 sm:grid-cols-[1fr_7rem]">
        <Field id="mh" label="Mail server"><input id="mh" className="input" value={form.host} onChange={(e) => setForm({ ...form, host: e.target.value })} placeholder="smtp.example.com" maxLength={200} /></Field>
        <Field id="mp" label="Port"><input id="mp" className="input" inputMode="numeric" value={form.port} onChange={(e) => setForm({ ...form, port: e.target.value.replace(/\D/g, '') })} /></Field>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field id="mu" label="Username"><input id="mu" className="input" autoComplete="off" value={form.user} onChange={(e) => setForm({ ...form, user: e.target.value })} maxLength={200} /></Field>
        <Field id="mw" label="Password" hint={view.passwordSet ? 'A password is saved. Leave empty to keep it.' : undefined}><PasswordInput id="mw" autoComplete="off" required={false} value={form.password} onChange={(v) => setForm({ ...form, password: v })} /></Field>
      </div>
      <Field id="mf" label="From address"><input id="mf" type="email" className="input" value={form.sender} onChange={(e) => setForm({ ...form, sender: e.target.value })} maxLength={254} /></Field>
      <Toggle checked={form.tls} onChange={(v) => setForm({ ...form, tls: v })} label="Encrypt the connection" />
      <div className="flex flex-wrap gap-2">
        <button className="btn-primary" disabled={busy !== null}>{busy === 'save' && <Loader2 size={16} className="animate-spin" />} Save</button>
      </div>
      <div className="flex flex-wrap items-end gap-2 border-t border-white/10 pt-4">
        <div className="min-w-0 flex-1 basis-48">
          <Field id="mt" label="Send a test email to"><input id="mt" type="email" className="input" value={to} onChange={(e) => setTo(e.target.value)} /></Field>
        </div>
        <button type="button" className="btn" disabled={busy !== null || !to || !view.ready} onClick={() => void test()}>{busy === 'test' && <Loader2 size={16} className="animate-spin" />} Send test</button>
      </div>
    </form>
  )
}

function CommandSettings() {
  const [template, setTemplate] = useState('')
  const [example, setExample] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api
      .get<{ template: string; example: string }>('/api/command')
      .then((r) => {
        setTemplate(r.template)
        setExample(r.example)
      })
      .catch((e) => setError(friendly(e)))
  }, [])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setDone(null)
    try {
      const r = await api.put<{ template: string; example: string }>('/api/admin/command', { template })
      setTemplate(r.template)
      setExample(r.example)
      setDone('Saved.')
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={save} className="space-y-3">
      <p className="muted">
        This is the line that gets copied for Roblox. Write <code className="rounded bg-white/10 px-1">{'{message}'}</code> where the broadcast text should go. Check the command in the Emergency Hamburg wiki or in the game before you rely on it.
      </p>
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="ct" label="Command"><input id="ct" className="input font-mono" value={template} onChange={(e) => setTemplate(e.target.value)} maxLength={300} required /></Field>
      <p className="muted break-words text-xs">Example: <span className="font-mono text-zinc-200">{example}</span></p>
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Save</button>
    </form>
  )
}

function AccessSettings({ providers }: { providers: AuthProviders | null }) {
  const [on, setOn] = useState(providers?.appOnly ?? true)
  const [error, setError] = useState<string | null>(null)
  const change = async (v: boolean) => {
    setError(null)
    try {
      const r = await api.put<{ appOnly: boolean }>('/api/admin/access', { appOnly: v })
      setOn(r.appOnly)
    } catch (err) {
      setError(friendly(err))
    }
  }
  return (
    <div className="space-y-2">
      {error && <ErrorBox message={error} />}
      <Toggle checked={on} onChange={(v) => void change(v)} label="Everyone except owners must use the desktop app" hint="Owners can still open the site in a normal browser." />
      <p className="muted text-xs">This keeps people inside the app by default. It is a convenience check, not a hard security barrier, so do not rely on it to protect secrets.</p>
    </div>
  )
}

function UpdateSettings() {
  const [repo, setRepo] = useState('')
  const [info, setInfo] = useState<UpdateInfo | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get<{ repo: string | null }>('/api/admin/update').then((r) => setRepo(r.repo ?? '')).catch((e) => setError(friendly(e)))
  }, [])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setDone(null)
    try {
      await api.put('/api/admin/update', { repo: repo.trim() || null })
      setInfo(await api.post<UpdateInfo>('/api/admin/update/check', {}))
      setDone('Saved.')
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={save} className="space-y-3">
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="ur" label="GitHub repository" hint="Written as owner/name, for example boelleken1/nexus-connect."><input id="ur" className="input" value={repo} onChange={(e) => setRepo(e.target.value)} maxLength={160} /></Field>
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Save and check</button>
      {info && (
        <p className="muted break-words">
          {info.error ? info.error : info.available ? `Version ${info.latest} is available. You have ${info.current}.` : `You are up to date (${info.current}).`}
        </p>
      )}
    </form>
  )
}

function Users() {
  const { user: me } = useAuth()
  const [users, setUsers] = useState<User[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<'create' | 'transfer' | null>(null)
  const [pending, setPending] = useState<{ user: User; patch: { role?: Role; disabled?: boolean } } | null>(null)

  const load = useCallback(async () => {
    setUsers(await api.get<User[]>('/api/auth/users'))
  }, [])

  useEffect(() => {
    load().catch((e) => setError(friendly(e)))
  }, [load])

  const isOwner = me?.role === 'owner'
  const myRank = RANK[me?.role ?? 'viewer']

  const apply = async (u: User, patch: { role?: Role; disabled?: boolean }, confirmPassword?: string) => {
    setError(null)
    try {
      await api.patch(`/api/auth/users/${u.id}`, { ...patch, ...(confirmPassword ? { confirmPassword } : {}) })
      await load()
    } catch (err) {
      setError(friendly(err))
      throw err
    }
  }

  const change = (u: User, patch: { role?: Role; disabled?: boolean }) => {
    if (u.role === 'owner' || patch.role === 'owner') setPending({ user: u, patch })
    else void apply(u, patch).catch(() => undefined)
  }

  return (
    <div className="space-y-4">
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap gap-2">
        <button className="btn-primary" onClick={() => setOpen('create')}>Add person</button>
        {isOwner && <button className="btn" onClick={() => setOpen('transfer')}>Transfer ownership</button>}
      </div>
      {!users ? (
        <p className="muted">Loading</p>
      ) : (
        <ul className="divide-y divide-white/10">
          {users.map((u) => {
            const self = u.id === me?.id
            const locked = self || RANK[u.role] > myRank || (u.role === 'owner' && !isOwner)
            return (
              <li key={u.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0 flex-1 basis-52">
                  <p className="break-words text-sm text-zinc-100">{u.username}{self && <span className="muted"> (you)</span>}</p>
                  <p className="muted break-all text-xs">{u.email ?? 'No email'}{u.disabled ? ' - disabled' : ''} - last seen {u.lastLoginAt ? timeAgo(u.lastLoginAt) : 'never'}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select className="input !w-auto !py-1.5" aria-label={`Role for ${u.username}`} disabled={locked} value={u.role} onChange={(e) => change(u, { role: e.target.value as Role })}>
                    {ROLES.filter((r) => RANK[r] <= myRank && (r !== 'owner' || isOwner)).map((r) => (
                      <option key={r} value={r}>{r}</option>
                    ))}
                    {!ROLES.filter((r) => RANK[r] <= myRank).includes(u.role) && <option value={u.role}>{u.role}</option>}
                  </select>
                  <button className="btn" disabled={locked} onClick={() => change(u, { disabled: !u.disabled })}>{u.disabled ? 'Enable' : 'Disable'}</button>
                </div>
              </li>
            )
          })}
        </ul>
      )}
      <CreateUser open={open === 'create'} onClose={() => setOpen(null)} onDone={() => void load()} isOwner={isOwner} />
      <TransferModal open={open === 'transfer'} onClose={() => setOpen(null)} users={(users ?? []).filter((u) => u.id !== me?.id && !u.disabled)} onDone={() => window.location.reload()} />
      <ConfirmModal
        pending={pending}
        onClose={() => setPending(null)}
        onConfirm={async (pw) => {
          if (!pending) return
          await apply(pending.user, pending.patch, pw)
          setPending(null)
        }}
      />
    </div>
  )
}

function ConfirmModal({ pending, onClose, onConfirm }: { pending: { user: User; patch: { role?: Role; disabled?: boolean } } | null; onClose: () => void; onConfirm: (pw: string) => Promise<void> }) {
  const [pw, setPw] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    setPw('')
    setError(null)
  }, [pending])
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await onConfirm(pw)
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Modal open={Boolean(pending)} onClose={onClose} title="Confirm with your password">
      <form onSubmit={submit} className="space-y-3">
        <p className="muted">Changing an owner needs your own password.</p>
        {error && <ErrorBox message={error} />}
        <Field id="cpw" label="Your password"><PasswordInput id="cpw" autoComplete="current-password" value={pw} onChange={setPw} /></Field>
        <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Confirm</button>
      </form>
    </Modal>
  )
}

function CreateUser({ open, onClose, onDone, isOwner }: { open: boolean; onClose: () => void; onDone: () => void; isOwner: boolean }) {
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('viewer')
  const [mine, setMine] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/auth/users', {
        username: username.trim(),
        password,
        role,
        ...(email.trim() ? { email: email.trim() } : {}),
        ...(role === 'owner' ? { confirmPassword: mine } : {}),
      })
      setUsername('')
      setEmail('')
      setPassword('')
      setMine('')
      setRole('viewer')
      onDone()
      onClose()
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Add a person">
      <form onSubmit={submit} className="space-y-3">
        {error && <ErrorBox message={error} />}
        <Field id="nu" label="Username"><input id="nu" className="input" value={username} onChange={(e) => setUsername(e.target.value)} pattern="[A-Za-z0-9_.\-]{3,32}" required /></Field>
        <Field id="ne" label="Email (optional)"><input id="ne" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} /></Field>
        <Field id="npw" label="Temporary password" hint="At least 12 characters. Tell them to change it."><PasswordInput id="npw" autoComplete="new-password" minLength={12} value={password} onChange={setPassword} /></Field>
        <Field id="nr" label="Role" hint={ROLE_HINT[role]}>
          <select id="nr" className="input" value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {ROLES.filter((r) => r !== 'owner' || isOwner).map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </Field>
        {role === 'owner' && <Field id="nm" label="Your password" hint="Needed to create another owner."><PasswordInput id="nm" autoComplete="current-password" value={mine} onChange={setMine} /></Field>}
        <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Create</button>
      </form>
    </Modal>
  )
}

function TransferModal({ open, onClose, users, onDone }: { open: boolean; onClose: () => void; users: User[]; onDone: () => void }) {
  const [target, setTarget] = useState('')
  const [pw, setPw] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/auth/transfer-ownership', { userId: target, password: pw })
      onDone()
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Transfer ownership">
      <form onSubmit={submit} className="space-y-3">
        <Notice tone="warn">The person you pick becomes an owner and you become an admin. Only they can give it back.</Notice>
        {error && <ErrorBox message={error} />}
        <Field id="tt" label="New owner">
          <select id="tt" className="input" value={target} onChange={(e) => setTarget(e.target.value)} required>
            <option value="">Choose a person</option>
            {users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}
          </select>
        </Field>
        <Field id="tp" label="Your password"><PasswordInput id="tp" autoComplete="current-password" value={pw} onChange={setPw} /></Field>
        <button className="btn-primary" disabled={busy || !target}>{busy && <Loader2 size={16} className="animate-spin" />} Transfer</button>
      </form>
    </Modal>
  )
}

export default function SettingsPage() {
  const { user, can } = useAuth()
  const { settings, saveSettings, agent } = useLive()
  const [providers, setProviders] = useState<AuthProviders | null>(null)

  useEffect(() => {
    api.get<AuthProviders>('/api/auth/providers').then(setProviders).catch(() => undefined)
  }, [])

  const online = agent.agents.filter((a) => a.connected)

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="!text-3xl">Settings</h1>

      <Panel title="Your account">
        <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
          <div className="min-w-0"><dt className="muted">Username</dt><dd className="break-words text-zinc-100">{user?.username}</dd></div>
          <div className="min-w-0"><dt className="muted">Role</dt><dd className="text-zinc-100">{user?.role}</dd></div>
          <div className="min-w-0"><dt className="muted">Email</dt><dd className="break-all text-zinc-100">{user?.email ?? 'None'}</dd></div>
          <div className="min-w-0"><dt className="muted">Last sign-in</dt><dd className="text-zinc-100">{fmt(user?.lastLoginAt)}</dd></div>
        </dl>
      </Panel>

      <Panel title="Desktop agent">
        {online.length ? (
          <ul className="space-y-1 text-sm text-zinc-100">
            {online.map((a) => (
              <li key={a.id} className="break-words">{a.hostname ?? 'Unknown computer'} <span className="muted">version {a.version ?? '?'}</span></li>
            ))}
          </ul>
        ) : (
          <p className="muted">No agent is connected. Open the Nexus Agent on the computer where Roblox runs.</p>
        )}
      </Panel>

      <Panel title="Linked sign-in">
        <Linked providers={providers} />
      </Panel>

      {user?.hasPassword !== false && (
        <Panel title="Password">
          <PasswordForm />
        </Panel>
      )}

      <Panel title="Preferences">
        <div className="divide-y divide-white/10">
          <Toggle checked={settings.notifications.toasts} onChange={(v) => void saveSettings({ notifications: { toasts: v } })} label="Pop-up notifications" />
          <Toggle checked={settings.notifications.failuresOnly} onChange={(v) => void saveSettings({ notifications: { failuresOnly: v } })} label="Only notify me about problems" />
          <Toggle checked={settings.appearance.compact} onChange={(v) => void saveSettings({ appearance: { compact: v } })} label="Compact layout" />
          <Toggle checked={settings.appearance.reducedMotion} onChange={(v) => void saveSettings({ appearance: { reducedMotion: v } })} label="Reduce animations" />
        </div>
      </Panel>

      {can('admin') && (
        <Panel title="People">
          <Users />
        </Panel>
      )}

      {can('owner') && (
        <>
          <Panel title="Broadcast command"><CommandSettings /></Panel>
          <Panel title="Who can sign in"><SignInSettings /></Panel>
          <Panel title="Email"><MailSettings /></Panel>
          <Panel title="App access"><AccessSettings providers={providers} /></Panel>
          <Panel title="Updates"><UpdateSettings /></Panel>
        </>
      )}
    </div>
  )
}
