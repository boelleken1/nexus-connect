import { FormEvent, useCallback, useEffect, useRef, useState } from 'react'
import { KeyRound, ShieldCheck, UserPlus } from '../lib/icons'
import { api, errText } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useLive } from '../lib/live'
import { appleSignIn, discordRedirect, mountGoogle } from '../lib/sso'
import type { AuthProviders, Role, SsoProvider, UpdateInfo, User } from '../lib/types'
import { Empty, ErrorBox, Modal, Notice, Panel, ServerBadge, Toggle, fmt, timeAgo } from '../lib/ui'

const ROLES: Role[] = ['viewer', 'broadcaster', 'admin', 'developer']
const RANK: Record<Role, number> = { viewer: 0, broadcaster: 1, admin: 2, developer: 3 }

const ROLE_ABILITIES: Record<Role, string[]> = {
  viewer: ['See assigned servers and their status', 'Read broadcast history for assigned servers'],
  broadcaster: ['Everything a viewer can do', 'Send, schedule and remove broadcasts on assigned servers'],
  admin: ['Everything a broadcaster can do', 'Access every server', 'Add, connect and remove servers', 'Manage users below their own role'],
  developer: ['Everything an admin can do', 'Developer panel, logs, mock integration and tools'],
}

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <Panel title={title} className="scroll-mt-24">
      <div id={id}>{children}</div>
    </Panel>
  )
}

function PasswordForm({ onDone }: { onDone: () => void }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (next !== confirm) {
      setError('The new passwords do not match')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/auth/password', { currentPassword: current, newPassword: next })
      onDone()
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      {error && <ErrorBox message={error} />}
      <div>
        <label htmlFor="cp" className="mb-1 block text-sm text-zinc-300">Current password</label>
        <input id="cp" type="password" autoComplete="current-password" className="input" value={current} onChange={(e) => setCurrent(e.target.value)} required />
      </div>
      <div>
        <label htmlFor="np" className="mb-1 block text-sm text-zinc-300">New password</label>
        <input id="np" type="password" autoComplete="new-password" minLength={12} className="input" value={next} onChange={(e) => setNext(e.target.value)} required />
        <p className="muted mt-1">At least 12 characters. You will be signed out afterwards.</p>
      </div>
      <div>
        <label htmlFor="cf" className="mb-1 block text-sm text-zinc-300">Repeat new password</label>
        <input id="cf" type="password" autoComplete="new-password" className="input" value={confirm} onChange={(e) => setConfirm(e.target.value)} required />
      </div>
      <button className="btn-primary" disabled={busy}>Change password</button>
    </form>
  )
}

function LinkedSignIn() {
  const { user, setUser } = useAuth()
  const [providers, setProviders] = useState<AuthProviders | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<SsoProvider | null>(null)
  const googleEl = useRef<HTMLDivElement>(null)
  const [googleKey, setGoogleKey] = useState(0)
  const linkedGoogle = user?.providers?.includes('google') ?? false
  const linkedApple = user?.providers?.includes('apple') ?? false
  const linkedDiscord = user?.providers?.includes('discord') ?? false

  useEffect(() => {
    api.get<AuthProviders>('/api/auth/providers').then(setProviders).catch(() => setProviders(null))
  }, [])

  const link = useCallback(
    async (provider: SsoProvider, idToken: string, nonce: string) => {
      setBusy(provider)
      setError(null)
      try {
        setUser(await api.post<User>('/api/auth/sso/link', { provider, idToken, nonce }))
      } catch (e) {
        setError(errText(e))
        setGoogleKey((k) => k + 1)
      } finally {
        setBusy(null)
      }
    },
    [setUser],
  )

  const googleId = providers?.google?.clientId

  useEffect(() => {
    const el = googleEl.current
    if (!googleId || !el || linkedGoogle) return
    let alive = true
    mountGoogle(el, googleId, (idToken, nonce) => void link('google', idToken, nonce)).catch((e) => alive && setError(errText(e)))
    return () => {
      alive = false
    }
  }, [googleId, linkedGoogle, googleKey, link])

  const linkApple = async () => {
    if (!providers?.apple) return
    setBusy('apple')
    setError(null)
    try {
      const { idToken, nonce } = await appleSignIn(providers.apple.clientId, providers.apple.redirectUri)
      setUser(await api.post<User>('/api/auth/sso/link', { provider: 'apple', idToken, nonce }))
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(null)
    }
  }

  const linkDiscord = async () => {
    setBusy('discord')
    setError(null)
    try {
      await discordRedirect('link')
    } catch (e) {
      setError(errText(e))
      setBusy(null)
    }
  }

  const unlink = async (provider: SsoProvider) => {
    setBusy(provider)
    setError(null)
    try {
      setUser(await api.del<User>(`/api/auth/sso/${provider}`))
    } catch (e) {
      setError(errText(e))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="space-y-3">
      {error && <ErrorBox message={error} />}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-zinc-300">Google</span>
        {linkedGoogle ? (
          <button className="btn !px-3 !py-1" disabled={busy !== null} onClick={() => void unlink('google')}>Unlink</button>
        ) : providers?.google ? (
          <div ref={googleEl} className="min-h-[44px]" />
        ) : (
          <span className="muted text-xs">Not set up on this server</span>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-zinc-300">Apple</span>
        {linkedApple ? (
          <button className="btn !px-3 !py-1" disabled={busy !== null} onClick={() => void unlink('apple')}>Unlink</button>
        ) : providers?.apple ? (
          <button className="btn !px-3 !py-1" disabled={busy !== null} onClick={() => void linkApple()}>Link Apple</button>
        ) : (
          <span className="muted text-xs">Not set up on this server</span>
        )}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-zinc-300">Discord</span>
        {linkedDiscord ? (
          <button className="btn !px-3 !py-1" disabled={busy !== null} onClick={() => void unlink('discord')}>Unlink</button>
        ) : providers?.discord ? (
          <button className="btn !px-3 !py-1" disabled={busy !== null} onClick={() => void linkDiscord()}>Link Discord</button>
        ) : (
          <span className="muted text-xs">Not set up on this server</span>
        )}
      </div>
      <p className="muted text-xs">Linked accounts can be used on the sign-in page instead of your password.</p>
    </div>
  )
}

function SsoAdmin() {
  const [google, setGoogle] = useState('')
  const [apple, setApple] = useState('')
  const [redirect, setRedirect] = useState('')
  const [signup, setSignup] = useState(false)
  const [discordId, setDiscordId] = useState('')
  const [discordSecret, setDiscordSecret] = useState('')
  const [discordSecretSet, setDiscordSecretSet] = useState(false)
  const [discordRedirectUri, setDiscordRedirectUri] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    api
      .get<{ googleClientId: string | null; appleClientId: string | null; appleRedirectUri: string | null; allowSignup: boolean; discordClientId: string | null; discordRedirectUri: string | null; discordSecretSet: boolean }>('/api/admin/sso')
      .then((c) => {
        setGoogle(c.googleClientId ?? '')
        setApple(c.appleClientId ?? '')
        setRedirect(c.appleRedirectUri ?? '')
        setSignup(c.allowSignup)
        setDiscordId(c.discordClientId ?? '')
        setDiscordRedirectUri(c.discordRedirectUri ?? '')
        setDiscordSecretSet(c.discordSecretSet)
      })
      .catch((e) => setError(errText(e)))
  }, [])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setSaved(false)
    try {
      await api.put('/api/admin/sso', {
        googleClientId: google.trim() || null,
        appleClientId: apple.trim() || null,
        appleRedirectUri: redirect.trim() || null,
        allowSignup: signup,
        discordClientId: discordId.trim() || null,
        discordRedirectUri: discordRedirectUri.trim() || null,
        ...(discordSecret.trim() ? { discordClientSecret: discordSecret.trim() } : {}),
      })
      setDiscordSecret('')
      setDiscordSecretSet((was) => was || Boolean(discordSecret.trim()))
      setSaved(true)
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={save} className="space-y-3">
      {error && <ErrorBox message={error} />}
      {saved && <Notice tone="info">Saved. The sign-in page uses these now.</Notice>}
      <div>
        <label htmlFor="gid" className="mb-1 block text-sm text-zinc-300">Google client ID</label>
        <input id="gid" className="input font-mono text-xs" value={google} onChange={(e) => setGoogle(e.target.value)} maxLength={200} placeholder="1234-abc.apps.googleusercontent.com" />
        <p className="muted mt-1 text-xs">Create a Web application OAuth client in Google Cloud and add {window.location.origin} as an authorized JavaScript origin.</p>
      </div>
      <div>
        <label htmlFor="aid" className="mb-1 block text-sm text-zinc-300">Apple Services ID</label>
        <input id="aid" className="input font-mono text-xs" value={apple} onChange={(e) => setApple(e.target.value)} maxLength={200} />
      </div>
      <div>
        <label htmlFor="ard" className="mb-1 block text-sm text-zinc-300">Apple redirect URL</label>
        <input id="ard" className="input font-mono text-xs" value={redirect} onChange={(e) => setRedirect(e.target.value)} maxLength={300} placeholder="https://your-domain/apple" />
        <p className="muted mt-1 text-xs">Apple only accepts https addresses you have verified with them.</p>
      </div>
      <div>
        <label htmlFor="did" className="mb-1 block text-sm text-zinc-300">Discord application (client) ID</label>
        <input id="did" className="input font-mono text-xs" value={discordId} onChange={(e) => setDiscordId(e.target.value)} maxLength={200} placeholder="123456789012345678" />
      </div>
      <div>
        <label htmlFor="dsec" className="mb-1 block text-sm text-zinc-300">Discord client secret</label>
        <input id="dsec" type="password" autoComplete="off" className="input font-mono text-xs" value={discordSecret} onChange={(e) => setDiscordSecret(e.target.value)} maxLength={200} placeholder={discordSecretSet ? 'Saved. Type a new one to replace it' : ''} />
        <p className="muted mt-1 text-xs">Stored in this server's database and never shown again.</p>
      </div>
      <div>
        <label htmlFor="drd" className="mb-1 block text-sm text-zinc-300">Discord redirect URL</label>
        <input id="drd" className="input font-mono text-xs" value={discordRedirectUri} onChange={(e) => setDiscordRedirectUri(e.target.value)} maxLength={300} placeholder={`${window.location.origin}/auth/discord`} />
        <p className="muted mt-1 text-xs">Add this exact address under OAuth2, Redirects in the Discord Developer Portal. Only the identify and email scopes are requested.</p>
      </div>
      <Toggle label="Let new Google, Apple or Discord users create a viewer account" hint="They get no server access until an admin grants it" checked={signup} onChange={setSignup} />
      <button className="btn-primary" disabled={busy}>Save sign-in settings</button>
    </form>
  )
}

function UpdateAdmin() {
  const [repo, setRepo] = useState('')
  const [current, setCurrent] = useState('')
  const [info, setInfo] = useState<UpdateInfo | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .get<{ repo: string | null; current: string }>('/api/admin/update')
      .then((c) => {
        setRepo(c.repo ?? '')
        setCurrent(c.current)
      })
      .catch((e) => setError(errText(e)))
  }, [])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const saved = await api.put<{ repo: string | null }>('/api/admin/update', { repo: repo.trim() || null })
      setRepo(saved.repo ?? '')
      setInfo(await api.post<UpdateInfo>('/api/admin/update/check'))
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  const check = async () => {
    setBusy(true)
    setError(null)
    try {
      setInfo(await api.post<UpdateInfo>('/api/admin/update/check'))
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={save} className="space-y-4">
      {error && <ErrorBox message={error} />}
      <p className="muted">
        You are on version <span className="text-zinc-100">{current || '...'}</span>. Everyone signed in sees a banner when a newer release is published on GitHub.
      </p>
      <div>
        <label htmlFor="urepo" className="mb-1 block text-sm text-zinc-300">GitHub repository that publishes releases</label>
        <input id="urepo" className="input font-mono text-xs" value={repo} onChange={(e) => setRepo(e.target.value)} maxLength={160} placeholder="your-name/nexus-connect" />
        <p className="muted mt-1 text-xs">Leave empty to turn update checks off. The newest release should include NexusConnectSetup.exe.</p>
      </div>
      <div className="flex flex-wrap gap-2">
        <button className="btn-primary" disabled={busy}>Save</button>
        <button type="button" className="btn" disabled={busy || !repo.trim()} onClick={() => void check()}>Check now</button>
      </div>
      {info && (
        <p className="text-sm text-zinc-200">
          {info.error ?? (info.latest === null ? 'Update checks are off.' : info.available ? `Version ${info.latest} is available.` : `You are up to date (latest release ${info.latest}).`)}
        </p>
      )}
    </form>
  )
}

function UserAdmin() {
  const { user: me } = useAuth()
  const { servers } = useLive()
  const [users, setUsers] = useState<User[]>([])
  const [error, setError] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<User | null>(null)
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('viewer')
  const [serverIds, setServerIds] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const myRank = me ? RANK[me.role] : 0
  const assignable = ROLES.filter((r) => RANK[r] <= myRank)

  const load = useCallback(async () => {
    try {
      setUsers(await api.get<User[]>('/api/auth/users'))
      setError(null)
    } catch (e) {
      setError(errText(e))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const toggleId = (id: string) => setServerIds((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]))

  const open = (u: User | null) => {
    setEditing(u)
    setCreating(true)
    setUsername(u?.username ?? '')
    setEmail(u?.email ?? '')
    setPassword('')
    setRole(u?.role ?? 'viewer')
    setServerIds(u?.serverIds ?? [])
    setError(null)
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      if (editing) await api.patch(`/api/auth/users/${editing.id}`, { role, serverIds, ...(email.trim() ? { email: email.trim() } : {}) })
      else await api.post('/api/auth/users', { username, password, role, serverIds, ...(email.trim() ? { email: email.trim() } : {}) })
      setCreating(false)
      await load()
    } catch (err) {
      setError(errText(err))
    } finally {
      setBusy(false)
    }
  }

  const setDisabled = async (u: User, disabled: boolean) => {
    try {
      await api.patch(`/api/auth/users/${u.id}`, { disabled })
      await load()
    } catch (err) {
      setError(errText(err))
    }
  }

  const needsServers = role === 'viewer' || role === 'broadcaster'

  return (
    <div className="space-y-3">
      {error && !creating && <ErrorBox message={error} />}
      <div className="flex justify-end">
        <button className="btn" onClick={() => open(null)}><UserPlus size={15} /> Add user</button>
      </div>
      {users.length === 0 ? (
        <Empty title="No users" />
      ) : (
        <div className="relative overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-sm">
            <thead className="border-b border-line text-zinc-400">
              <tr>
                <th className="py-2 pr-3 font-medium">User</th>
                <th className="py-2 pr-3 font-medium">Role</th>
                <th className="py-2 pr-3 font-medium">Servers</th>
                <th className="py-2 pr-3 font-medium">Last sign-in</th>
                <th className="py-2 font-medium" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {users.map((u) => {
                const locked = RANK[u.role] > myRank || u.id === me?.id
                return (
                  <tr key={u.id}>
                    <td className="py-2 pr-3 text-zinc-100">{u.username}{u.disabled && <span className="muted ml-2">disabled</span>}{u.email && <span className="muted block break-all text-xs">{u.email}</span>}</td>
                    <td className="py-2 pr-3 capitalize text-zinc-300">{u.role}</td>
                    <td className="py-2 pr-3 text-zinc-400">{RANK[u.role] >= RANK.admin ? 'All' : u.serverIds.length}</td>
                    <td className="py-2 pr-3 text-zinc-400">{fmt(u.lastLoginAt)}</td>
                    <td className="py-2 text-right">
                      {!locked && (
                        <span className="flex justify-end gap-2">
                          <button className="btn !px-3 !py-1" onClick={() => open(u)}>Edit</button>
                          <button className="btn !px-3 !py-1" onClick={() => void setDisabled(u, !u.disabled)}>{u.disabled ? 'Enable' : 'Disable'}</button>
                        </span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={creating} onClose={() => setCreating(false)} title={editing ? `Edit ${editing.username}` : 'Add user'}>
        <form onSubmit={submit} className="space-y-3">
          {error && <ErrorBox message={error} />}
          {!editing && (
            <>
              <div>
                <label htmlFor="un" className="mb-1 block text-sm text-zinc-300">Username</label>
                <input id="un" className="input" value={username} onChange={(e) => setUsername(e.target.value)} pattern="[A-Za-z0-9_.\-]{3,32}" required />
              </div>
              <div>
                <label htmlFor="pw" className="mb-1 block text-sm text-zinc-300">Temporary password</label>
                <input id="pw" type="password" autoComplete="new-password" className="input" minLength={12} value={password} onChange={(e) => setPassword(e.target.value)} required />
              </div>
            </>
          )}
          <div>
            <label htmlFor="em" className="mb-1 block text-sm text-zinc-300">Email (lets them sign in with email, Google, Apple or Discord)</label>
            <input id="em" type="email" className="input" autoComplete="off" value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} />
          </div>
          <div>
            <label htmlFor="rl" className="mb-1 block text-sm text-zinc-300">Role</label>
            <select id="rl" className="input" value={role} onChange={(e) => setRole(e.target.value as Role)}>
              {assignable.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          {needsServers ? (
            <fieldset>
              <legend className="mb-1 text-sm text-zinc-300">Server access</legend>
              {servers.length === 0 ? (
                <p className="muted">No servers exist yet.</p>
              ) : (
                <div className="max-h-44 space-y-1 overflow-y-auto rounded-xl border border-line p-2">
                  {servers.map((s) => (
                    <label key={s.id} className="flex cursor-pointer items-center gap-2 rounded-xl px-2 py-1 text-sm hover:bg-zinc-800/50">
                      <input type="checkbox" className="accent-accent" checked={serverIds.includes(s.id)} onChange={() => toggleId(s.id)} />
                      {s.name}
                    </label>
                  ))}
                </div>
              )}
            </fieldset>
          ) : (
            <p className="muted">Admins and developers can access every server.</p>
          )}
          <div className="flex justify-end gap-2">
            <button type="button" className="btn" onClick={() => setCreating(false)}>Cancel</button>
            <button className="btn-primary" disabled={busy}>{editing ? 'Save changes' : 'Add user'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default function SettingsPage() {
  const { user, logout, can } = useAuth()
  const { servers, settings, saveSettings, agent } = useLive()
  const [error, setError] = useState<string | null>(null)

  const save = async (patch: Parameters<typeof saveSettings>[0]) => {
    try {
      await saveSettings(patch)
      setError(null)
    } catch (e) {
      setError(errText(e))
    }
  }

  if (!user) return null

  return (
    <div className="space-y-6">
      <div>
        <h1>Settings</h1>
        <p className="muted">Your account, preferences and access.</p>
      </div>
      {error && <ErrorBox message={error} />}

      <div className="grid gap-6 lg:grid-cols-2">
        <Section id="account" title="Account">
          <dl className="grid grid-cols-2 gap-y-2 text-sm">
            <dt className="text-zinc-400">Username</dt><dd className="text-zinc-100">{user.username}</dd>
            <dt className="text-zinc-400">Email</dt><dd className="break-all text-zinc-100">{user.email ?? 'Not set'}</dd>
            <dt className="text-zinc-400">Role</dt><dd className="capitalize text-zinc-100">{user.role}</dd>
            <dt className="text-zinc-400">Last sign-in</dt><dd className="text-zinc-100">{fmt(user.lastLoginAt)}</dd>
          </dl>
        </Section>

        <Section id="signin" title="Linked sign-in">
          {user.email ? <LinkedSignIn /> : <p className="muted">Ask an admin to add your email address to your account, then link Google, Apple or Discord here.</p>}
        </Section>

        <Section id="security" title="Security">
          <div className="space-y-4">
            <PasswordForm onDone={() => void logout()} />
            <div className="border-t border-line pt-4">
              <p className="muted mb-3 flex items-center gap-2"><ShieldCheck size={15} /> Signing out ends this session on the server.</p>
              <button className="btn" onClick={() => void logout()}><KeyRound size={15} /> Sign out</button>
            </div>
          </div>
        </Section>

        <Section id="notifications" title="Notifications">
          <Toggle label="Show live notifications" hint="Server status changes and broadcast results" checked={settings.notifications.toasts} onChange={(v) => void save({ notifications: { toasts: v } })} />
          <Toggle label="Failures and outages only" hint="Hide success messages" checked={settings.notifications.failuresOnly} onChange={(v) => void save({ notifications: { failuresOnly: v } })} />
        </Section>

        <Section id="appearance" title="Appearance">
          <Toggle label="Compact layout" hint="Smaller text and tighter lists" checked={settings.appearance.compact} onChange={(v) => void save({ appearance: { compact: v } })} />
          <Toggle label="Reduce motion" hint="Turn off animations and transitions" checked={settings.appearance.reducedMotion} onChange={(v) => void save({ appearance: { reducedMotion: v } })} />
        </Section>

        <Section id="permissions" title="Permissions">
          <p className="mb-2 text-sm text-zinc-300">Your role is <strong className="capitalize text-white">{user.role}</strong>. It allows you to:</p>
          <ul className="list-disc space-y-1 pl-5 text-sm text-zinc-300">
            {ROLE_ABILITIES[user.role].map((a) => <li key={a}>{a}</li>)}
          </ul>
        </Section>

        <Section id="agent" title="Desktop agent">
          {!can('broadcaster') ? (
            <p className="muted">The desktop agent is for broadcasters. Your role cannot send broadcasts.</p>
          ) : agent.agents.length === 0 ? (
            <Empty title="No desktop agent yet" hint="Install Nexus Connect Agent on your Windows 10 or 11 PC and sign in with this account. It appears here once connected." />
          ) : (
            <ul className="divide-y divide-line">
              {agent.agents.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <span>
                    <span className="block text-zinc-100">{a.hostname ?? 'Unknown PC'}</span>
                    <span className="muted">v{a.version ?? '?'}, seen {timeAgo(a.lastSeen)}</span>
                  </span>
                  <span className={`flex items-center gap-2 ${a.connected ? 'text-signal' : 'text-zinc-500'}`}>
                    <span className={`h-1.5 w-1.5 rounded-full ${a.connected ? 'bg-signal' : 'bg-zinc-600'}`} />
                    {a.connected ? 'Connected' : 'Offline'}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Section>

        <Section id="servers" title="Connected servers">
          {servers.length === 0 ? (
            <Empty title="No accessible servers" hint="An admin can grant you access." />
          ) : (
            <ul className="divide-y divide-line">
              {servers.map((s) => (
                <li key={s.id} className="flex items-center justify-between py-2 text-sm">
                  <span className="text-zinc-100">{s.name}</span>
                  <ServerBadge server={s} />
                </li>
              ))}
            </ul>
          )}
        </Section>
      </div>

      {can('admin') && (
        <Panel title="Sign-in providers">
          <SsoAdmin />
        </Panel>
      )}

      {can('admin') && (
        <Panel title="Updates">
          <UpdateAdmin />
        </Panel>
      )}

      {can('admin') ? (
        <Panel title="User management">
          <UserAdmin />
        </Panel>
      ) : (
        <Notice tone="info">User management is available to admins.</Notice>
      )}
    </div>
  )
}
