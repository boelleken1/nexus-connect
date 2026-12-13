import { FormEvent, useCallback, useEffect, useRef, useState } from 'react'
import { Copy, Discord, Google, Loader2, Trash2 } from '../lib/icons'
import { api, friendly } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { OAuthProvider, oauthRedirect, redirectUriFor } from '../lib/sso'
import { ThemeChoice, useTheme } from '../lib/theme'
import type { AuthProviders, Invite, Role, SsoProvider, UpdateInfo, User } from '../lib/types'
import { ErrorBox, Field, Modal, Notice, Panel, PasswordInput, Toggle, fmt, timeAgo } from '../lib/ui'
import { MIN_PASSWORD, emailProblem, passwordProblem } from '../lib/validate'

const RANK: Record<Role, number> = { viewer: 0, broadcaster: 1, admin: 2, owner: 3 }
const INVITE_ROLES: Role[] = ['viewer', 'broadcaster', 'admin']

const ROLE_HINT: Record<Role, string> = {
  viewer: 'Can look at broadcasts and history.',
  broadcaster: 'Can also run broadcasts.',
  admin: 'Can also manage viewers and broadcasters.',
  owner: 'Full control. Only one owner exists. Use Transfer ownership to hand it over.',
}

function Saved({ text }: { text: string | null }) {
  return text ? <p className="text-sm text-signal" role="status">{text}</p> : null
}

function CopyRow({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopied(false)
    }
  }
  return (
    <div className="min-w-0">
      <p className="muted text-xs">{label}</p>
      <div className="mt-1 flex items-center gap-2">
        <code className="min-w-0 flex-1 break-all rounded-lg bg-surface/10 px-2.5 py-1.5 text-xs text-fg">{value}</code>
        <button type="button" className="btn !px-2.5 !py-1.5" onClick={() => void copy()} aria-label={`Copy ${label}`}>
          <Copy size={14} /> <span className="text-xs">{copied ? 'Copied' : 'Copy'}</span>
        </button>
      </div>
    </div>
  )
}

function AppearanceSettings() {
  const [choice, setChoice] = useTheme()
  const options: [ThemeChoice, string][] = [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']]
  return (
    <div className="space-y-2">
      <p className="text-sm font-medium text-fg">Theme</p>
      <div className="inline-flex flex-wrap gap-1 rounded-full border border-edge/20 p-1" role="radiogroup" aria-label="Theme">
        {options.map(([key, label]) => (
          <button key={key} type="button" role="radio" aria-checked={choice === key} onClick={() => setChoice(key)} className={`rounded-full px-4 py-1.5 text-sm transition-colors ${choice === key ? 'bg-surface/25 text-fg' : 'text-muted hover:text-fg'}`}>
            {label}
          </button>
        ))}
      </div>
    </div>
  )
}

function AgentPair() {
  const [code, setCode] = useState<string | null>(null)
  const [left, setLeft] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!code) return
    const timer = window.setInterval(() => {
      setLeft((n) => {
        if (n <= 1) {
          setCode(null)
          return 0
        }
        return n - 1
      })
    }, 1000)
    return () => window.clearInterval(timer)
  }, [code])

  const make = async () => {
    setBusy(true)
    setError(null)
    try {
      const r = await api.post<{ code: string; expiresInSeconds: number }>('/api/agent/pair', {})
      setCode(r.code)
      setLeft(r.expiresInSeconds)
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  const mm = String(Math.floor(left / 60)).padStart(1, '0')
  const ss = String(left % 60).padStart(2, '0')
  return (
    <div className="space-y-3">
      {error && <ErrorBox message={error} />}
      <p className="muted">Open the Nexus Agent on the computer where Roblox runs and type this code in. It works once, for 10 minutes. You do not need a password, so this also works for Google and Discord accounts.</p>
      {code ? (
        <div className="space-y-2">
          <p className="break-all rounded-2xl border border-edge/25 bg-surface/10 px-4 py-3 text-center font-mono text-3xl tracking-[0.25em] text-fg" aria-live="polite">{code}</p>
          <p className="muted text-center text-xs">Expires in {mm}:{ss}</p>
          <div className="flex justify-center"><CopyRow label="Pairing code" value={code} /></div>
        </div>
      ) : (
        <button className="btn-primary" disabled={busy} onClick={() => void make()}>
          {busy && <Loader2 size={16} className="animate-spin" />} Get a pairing code
        </button>
      )}
    </div>
  )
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
    const problem = passwordProblem(next) ?? (next !== confirm ? 'The new passwords do not match.' : null)
    if (problem) {
      setError(problem)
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
    <form onSubmit={submit} noValidate className="space-y-3">
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="cp" label="Current password"><PasswordInput id="cp" autoComplete="current-password" required={false} placeholder="Your current password" value={current} onChange={setCurrent} /></Field>
      <Field id="np" label="New password"><PasswordInput id="np" autoComplete="new-password" minLength={MIN_PASSWORD} required={false} placeholder="Choose a new password" value={next} onChange={setNext} /></Field>
      <Field id="np2" label="Repeat new password"><PasswordInput id="np2" autoComplete="new-password" required={false} placeholder="Repeat it" value={confirm} onChange={setConfirm} /></Field>
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Change password</button>
    </form>
  )
}

function Linked({ providers }: { providers: AuthProviders | null }) {
  const { user, setUser } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<SsoProvider | null>(null)
  const linked = user?.providers ?? []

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

  const link = async (p: OAuthProvider) => {
    setBusy(p)
    setError(null)
    try {
      await oauthRedirect(p, 'link')
    } catch (err) {
      setError(friendly(err))
      setBusy(null)
    }
  }

  const row = (p: OAuthProvider, label: string, icon: JSX.Element) => (
    <div key={p} className="flex flex-wrap items-center justify-between gap-3 py-2">
      <span className="flex min-w-0 items-center gap-2 text-sm text-fg">{icon}<span className="min-w-0 break-words">{label}</span></span>
      {linked.includes(p) ? (
        <button className="btn" disabled={busy === p} onClick={() => void unlink(p)}>Unlink</button>
      ) : providers?.[p] ? (
        <button className="btn" disabled={busy !== null} onClick={() => void link(p)}>Link</button>
      ) : (
        <span className="muted text-xs">Not set up</span>
      )}
    </div>
  )

  return (
    <div className="divide-y divide-edge/10">
      {error && <ErrorBox message={error} />}
      {row('google', 'Google', <Google size={16} />)}
      {row('discord', 'Discord', <Discord size={16} />)}
    </div>
  )
}

interface SsoView {
  allowSignup: boolean
  googleClientId: string | null
  googleRedirectUri: string | null
  googleSecretSet: boolean
  discordClientId: string | null
  discordRedirectUri: string | null
  discordSecretSet: boolean
}

function SignInSettings() {
  const [view, setView] = useState<SsoView | null>(null)
  const [form, setForm] = useState({ allow: false, gId: '', gSecret: '', gRedirect: '', dId: '', dSecret: '', dRedirect: '' })
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    const v = await api.get<SsoView>('/api/admin/sso')
    setView(v)
    setForm({ allow: v.allowSignup, gId: v.googleClientId ?? '', gSecret: '', gRedirect: v.googleRedirectUri ?? '', dId: v.discordClientId ?? '', dSecret: '', dRedirect: v.discordRedirectUri ?? '' })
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
      allowSignup: form.allow,
      googleClientId: form.gId.trim() || null,
      googleRedirectUri: form.gRedirect.trim() || null,
      discordClientId: form.dId.trim() || null,
      discordRedirectUri: form.dRedirect.trim() || null,
    }
    if (form.gSecret) body.googleClientSecret = form.gSecret
    if (form.dSecret) body.discordClientSecret = form.dSecret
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
    <form onSubmit={submit} className="space-y-5">
      {error && <ErrorBox message={error} />}
      <Saved text={done} />

      <section className="space-y-3">
        <h3 className="flex items-center gap-2 text-base font-medium text-fg"><Google size={16} /> Google</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field id="gi" label="Client ID" hint="From Google Cloud Console, under Credentials."><input id="gi" className="input" placeholder="123456-abc.apps.googleusercontent.com" value={form.gId} onChange={set('gId')} maxLength={200} /></Field>
          <Field id="gs" label="Client secret" hint={view.googleSecretSet ? 'A secret is saved. Leave empty to keep it.' : 'Shown once by Google when you create the credential.'}><PasswordInput id="gs" autoComplete="off" required={false} placeholder="GOCSPX-..." value={form.gSecret} onChange={(v) => setForm((f) => ({ ...f, gSecret: v }))} /></Field>
        </div>
        <CopyRow label="Authorized redirect URI to add in Google" value={form.gRedirect.trim() || redirectUriFor('google')} />
        <Field id="gr" label="Different redirect URL (optional)" hint="Only fill this in if you reach the app through a different address than the one above."><input id="gr" className="input" placeholder={redirectUriFor('google')} value={form.gRedirect} onChange={set('gRedirect')} maxLength={300} /></Field>
      </section>

      <section className="space-y-3 border-t border-edge/10 pt-4">
        <h3 className="flex items-center gap-2 text-base font-medium text-fg"><Discord size={16} /> Discord</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field id="di" label="Client ID" hint="From the Discord Developer Portal, under OAuth2."><input id="di" className="input" placeholder="123456789012345678" value={form.dId} onChange={set('dId')} maxLength={200} /></Field>
          <Field id="ds" label="Client secret" hint={view.discordSecretSet ? 'A secret is saved. Leave empty to keep it.' : 'Press Reset Secret in the portal to see it.'}><PasswordInput id="ds" autoComplete="off" required={false} placeholder="Client secret" value={form.dSecret} onChange={(v) => setForm((f) => ({ ...f, dSecret: v }))} /></Field>
        </div>
        <CopyRow label="Redirect to add in Discord (OAuth2, Redirects)" value={form.dRedirect.trim() || redirectUriFor('discord')} />
        <Field id="dr" label="Different redirect URL (optional)" hint="Discord says invalid redirect_uri when this does not match the portal letter for letter."><input id="dr" className="input" placeholder={redirectUriFor('discord')} value={form.dRedirect} onChange={set('dRedirect')} maxLength={300} /></Field>
      </section>

      <Toggle checked={form.allow} onChange={(v) => setForm((f) => ({ ...f, allow: v }))} label="Let anyone create an account" hint="Anyone with a Google or Discord account starts as a viewer. Turn this off to allow only invited email addresses." />
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Save</button>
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
        This is the line that gets copied for Roblox. Write <code className="rounded bg-surface/10 px-1">{'{message}'}</code> where the broadcast text should go. Check the command in the Emergency Hamburg wiki or in the game before you rely on it.
      </p>
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <Field id="ct" label="Command" hint="Include {message} where the broadcast text goes."><input id="ct" placeholder="message broadcast @all {message}" className="input font-mono" value={template} onChange={(e) => setTemplate(e.target.value)} maxLength={300} required /></Field>
      <p className="muted break-words text-xs">Example: <span className="font-mono text-fg">{example}</span></p>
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
      <Field id="ur" label="GitHub repository" hint="Written as owner/name, for example boelleken1/nexus-connect."><input id="ur" placeholder="owner/name" className="input" value={repo} onChange={(e) => setRepo(e.target.value)} maxLength={160} /></Field>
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
  const [invites, setInvites] = useState<Invite[]>([])
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<'transfer' | null>(null)
  const [removing, setRemoving] = useState<User | null>(null)

  const load = useCallback(async () => {
    const [u, i] = await Promise.all([api.get<User[]>('/api/auth/users'), api.get<Invite[]>('/api/auth/invites')])
    setUsers(u)
    setInvites(i)
  }, [])

  useEffect(() => {
    load().catch((e) => setError(friendly(e)))
  }, [load])

  const isOwner = me?.role === 'owner'
  const myRank = RANK[me?.role ?? 'viewer']

  const patch = async (u: User, body: { role?: Role; disabled?: boolean }) => {
    setError(null)
    try {
      await api.patch(`/api/auth/users/${u.id}`, body)
      await load()
    } catch (err) {
      setError(friendly(err))
    }
  }

  const dropInvite = async (i: Invite) => {
    setError(null)
    try {
      await api.del(`/api/auth/invites/${i.id}`)
      await load()
    } catch (err) {
      setError(friendly(err))
    }
  }

  const drop = async () => {
    if (!removing) return
    setError(null)
    try {
      await api.del(`/api/auth/users/${removing.id}`)
      setRemoving(null)
      await load()
    } catch (err) {
      setError(friendly(err))
      setRemoving(null)
    }
  }

  return (
    <div className="space-y-5">
      {error && <ErrorBox message={error} />}
      <InviteForm onDone={() => void load()} myRank={myRank} isOwner={isOwner} />

      {invites.length > 0 && (
        <div>
          <h3 className="mb-1 text-base font-medium text-fg">Waiting for sign-up</h3>
          <ul className="divide-y divide-edge/10">
            {invites.map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
                <div className="min-w-0 flex-1 basis-52">
                  <p className="break-all text-sm text-fg">{i.email}</p>
                  <p className="muted text-xs">{i.role} - waiting for their Google or Discord sign-in</p>
                </div>
                <button className="btn" onClick={() => void dropInvite(i)} aria-label={`Remove invite for ${i.email}`}><Trash2 size={14} /> Remove</button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div>
        <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-medium text-fg">People</h3>
          {isOwner && <button className="btn" onClick={() => setOpen('transfer')}>Transfer ownership</button>}
        </div>
        {!users ? (
          <p className="muted">Loading</p>
        ) : (
          <ul className="divide-y divide-edge/10">
            {users.map((u) => {
              const self = u.id === me?.id
              const isOwnerRow = u.role === 'owner'
              const locked = self || isOwnerRow || (!isOwner && RANK[u.role] >= myRank)
              return (
                <li key={u.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div className="min-w-0 flex-1 basis-52">
                    <p className="break-words text-sm text-fg">{u.displayName || u.username}{self && <span className="muted"> (you)</span>}</p>
                    <p className="muted break-all text-xs">{u.username} - {u.email ?? 'No email'}{u.disabled ? ' - disabled' : ''} - last seen {u.lastLoginAt ? timeAgo(u.lastLoginAt) : 'never'}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {isOwnerRow ? (
                      <span className="rounded-full border border-edge/25 px-3 py-1 text-sm text-fg">owner</span>
                    ) : (
                      <select className="input !w-auto !py-1.5" aria-label={`Role for ${u.username}`} disabled={locked} value={u.role} onChange={(e) => void patch(u, { role: e.target.value as Role })}>
                        {INVITE_ROLES.filter((r) => isOwner || RANK[r] < myRank).map((r) => <option key={r} value={r}>{r}</option>)}
                        {!INVITE_ROLES.filter((r) => isOwner || RANK[r] < myRank).includes(u.role) && <option value={u.role}>{u.role}</option>}
                      </select>
                    )}
                    <button className="btn" disabled={locked} onClick={() => void patch(u, { disabled: !u.disabled })}>{u.disabled ? 'Enable' : 'Disable'}</button>
                    <button className="btn" disabled={locked} onClick={() => setRemoving(u)} aria-label={`Remove ${u.username}`}><Trash2 size={14} /></button>
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </div>

      <TransferModal open={open === 'transfer'} onClose={() => setOpen(null)} users={(users ?? []).filter((u) => u.id !== me?.id && !u.disabled)} onDone={() => window.location.reload()} />
      <Modal open={Boolean(removing)} onClose={() => setRemoving(null)} title="Remove this person?">
        <div className="space-y-3">
          <p className="muted break-words">{removing?.username} loses access right away and their account is deleted. This cannot be undone.</p>
          <div className="flex flex-wrap gap-2">
            <button className="btn-primary" onClick={() => void drop()}>Remove</button>
            <button className="btn" onClick={() => setRemoving(null)}>Cancel</button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

function InviteForm({ onDone, myRank, isOwner }: { onDone: () => void; myRank: number; isOwner: boolean }) {
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<Role>('viewer')
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const roles = INVITE_ROLES.filter((r) => isOwner || RANK[r] < myRank)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const p = emailProblem(email)
    setProblem(p)
    setDone(null)
    if (p) return
    setBusy(true)
    setError(null)
    try {
      const r = await api.post<Invite>('/api/auth/invites', { email: email.trim(), role })
      setDone(`Invite saved for ${r.email}. Tell them to sign in with Google or Discord using that address.`)
      setEmail('')
      onDone()
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-3">
      <h3 className="text-base font-medium text-fg">Invite someone by email address</h3>
      <p className="muted">No emails are sent. Tell them to sign in with Google or Discord using this address. They get this role when they do, and only real, verified accounts can sign up.</p>
      {error && <ErrorBox message={error} />}
      <Saved text={done} />
      <div className="grid gap-3 sm:grid-cols-[1fr_12rem]">
        <Field id="ie" label="Their email" error={problem}><input id="ie" type="email" className="input" placeholder="friend@example.com" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} aria-invalid={problem ? true : undefined} /></Field>
        <Field id="ir" label="Role" hint={ROLE_HINT[role]}>
          <select id="ir" className="input" value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {roles.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </Field>
      </div>
      <button className="btn-primary" disabled={busy}>{busy && <Loader2 size={16} className="animate-spin" />} Send invite</button>
    </form>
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
        <Notice tone="warn">The person you pick becomes the only owner and you become an admin. Only they can give it back.</Notice>
        {error && <ErrorBox message={error} />}
        <Field id="tt" label="New owner">
          <select id="tt" className="input" value={target} onChange={(e) => setTarget(e.target.value)} required>
            <option value="">Choose a person</option>
            {users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}
          </select>
        </Field>
        <Field id="tp" label="Your password" hint="We ask again so nobody can hand over ownership from an open screen."><PasswordInput id="tp" autoComplete="current-password" placeholder="Your password" value={pw} onChange={setPw} /></Field>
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
          <div className="min-w-0"><dt className="muted">Username</dt><dd className="break-words text-fg">{user?.username}</dd></div>
          <div className="min-w-0"><dt className="muted">Role</dt><dd className="text-fg">{user?.role}</dd></div>
          <div className="min-w-0"><dt className="muted">Email</dt><dd className="break-all text-fg">{user?.email ?? 'None'}</dd></div>
          <div className="min-w-0"><dt className="muted">Last sign-in</dt><dd className="text-fg">{fmt(user?.lastLoginAt)}</dd></div>
        </dl>
      </Panel>

      <Panel title="Desktop agent">
        {online.length ? (
          <ul className="space-y-1 text-sm text-fg">
            {online.map((a) => (
              <li key={a.id} className="break-words">{a.hostname ?? 'Unknown computer'} <span className="muted">version {a.version ?? '?'}</span></li>
            ))}
          </ul>
        ) : (
          <p className="muted">No agent is connected. Open the Nexus Agent on the computer where Roblox runs.</p>
        )}
      </Panel>

      <Panel title="Desktop agent pairing">
        {can('broadcaster') ? <AgentPair /> : <p className="muted">Only broadcasters and above can connect an agent.</p>}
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
        <AppearanceSettings />
        <div className="mt-3 divide-y divide-edge/10">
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
          <Panel title="App access"><AccessSettings providers={providers} /></Panel>
          <Panel title="Updates"><UpdateSettings /></Panel>
        </>
      )}
    </div>
  )
}
