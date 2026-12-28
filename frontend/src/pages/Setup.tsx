import { FormEvent, useState } from 'react'
import { Loader2 } from '../lib/icons'
import { api, friendly } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { User } from '../lib/types'
import { ErrorBox, Field, Notice, PasswordInput } from '../lib/ui'
import { UsernameField } from '../lib/fields'
import { MIN_PASSWORD, passwordProblem, usernameProblem } from '../lib/validate'
import { Mark } from '../components/Effects'

<<<<<<< HEAD
function JoinServer() {
  const [url, setUrl] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState(false)
  const join = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/shell/join', { url: url.trim() })
      setDone(true)
    } catch (err) {
      setError(friendly(err))
      setBusy(false)
    }
  }
  return (
    <form onSubmit={join} noValidate className="glass mt-4 min-w-0 space-y-3 p-7">
      <h2 className="!text-lg">Joining a friend's server instead?</h2>
      <p className="muted">If someone else runs Nexus Connect and sent you their address, enter it here. This copy then connects to their server and you will not create a second owner.</p>
      {error && <ErrorBox message={error} />}
      {done ? (
        <Notice tone="info">Restarting Nexus Connect and connecting to the server...</Notice>
      ) : (
        <>
          <Field id="js" label="Server address"><input id="js" className="input" placeholder="https://their-server.example.com" value={url} onChange={(e) => setUrl(e.target.value)} maxLength={300} /></Field>
          <button className="btn w-full" disabled={busy || !url.trim()}>{busy && <Loader2 size={16} className="animate-spin" />} Connect to that server</button>
        </>
      )}
    </form>
  )
}

export default function Setup({ onDone, allowed, canJoin = false }: { onDone: () => void; allowed: boolean; canJoin?: boolean }) {
=======
export default function Setup({ onDone, allowed }: { onDone: () => void; allowed: boolean }) {
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
  const { adopt } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<Record<string, string | null>>({})
  const [error, setError] = useState<string | null>(null)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    const found = { username: usernameProblem(username), password: passwordProblem(password), confirm: password === confirm ? null : 'The two passwords do not match.' }
    setProblems(found)
    if (Object.values(found).some(Boolean)) return
    setBusy(true)
    setError(null)
    try {
      const res = await api.post<{ accessToken: string; user: User }>('/api/setup', {
        username: username.trim(),
        password,
      })
      adopt(res.accessToken, res.user)
      onDone()
    } catch (err) {
      setError(friendly(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="relative z-10 flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="relative w-full max-w-[440px]">
        <form onSubmit={submit} noValidate className="glass min-w-0 space-y-4 p-7" style={{ animation: 'rise 0.7s cubic-bezier(.2,.7,.2,1) both' }}>
          <div className="flex items-center gap-3">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center "><Mark size={44} /></span>
            <div className="min-w-0">
              <h1 className="!text-2xl">Welcome to Nexus Connect</h1>
              <p className="muted">Create the owner account. There is only one owner at first, and only an owner can add another.</p>
            </div>
          </div>
          {!allowed && <Notice tone="warn">The first owner has to be created on the computer that runs this server. Open the app there.</Notice>}
          {error && <ErrorBox message={error} />}
          <UsernameField id="su" value={username} onChange={setUsername} placeholder="e.g. server_owner" />
          {problems.username && <p className="text-xs text-blood" role="alert">{problems.username}</p>}
          <Field id="sp" label="Password" error={problems.password}>
            <PasswordInput id="sp" autoComplete="new-password" minLength={MIN_PASSWORD} required={false} placeholder="Choose a password" value={password} onChange={setPassword} invalid={Boolean(problems.password)} />
          </Field>
          <Field id="sc" label="Repeat password" hint="Type the same password again." error={problems.confirm}>
            <PasswordInput id="sc" autoComplete="new-password" required={false} placeholder="Repeat it" value={confirm} onChange={setConfirm} invalid={Boolean(problems.confirm)} />
          </Field>
          <button className="btn-primary w-full" disabled={busy || !allowed}>
            {busy && <Loader2 size={16} className="animate-spin" />} Create owner account
          </button>
        </form>
<<<<<<< HEAD
        {canJoin && <JoinServer />}
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
      </div>
    </div>
  )
}
