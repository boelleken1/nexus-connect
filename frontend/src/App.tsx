import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { api } from './lib/api'
import { useAuth } from './lib/auth'
import type { Role } from './lib/types'
import { Spinner } from './lib/ui'
import Layout from './components/Layout'
import { Backdrop, Intro, useRipple } from './components/Effects'
import DiscordCallback from './pages/DiscordCallback'
import Login from './pages/Login'
import Setup from './pages/Setup'
import Dashboard from './pages/Dashboard'
import BroadcastPage from './pages/BroadcastPage'
import Servers from './pages/Servers'
import History from './pages/History'
import SettingsPage from './pages/SettingsPage'
import Developer from './pages/Developer'

function Guard({ role, children }: { role?: Role; children: JSX.Element }) {
  const { user, loading, can } = useAuth()
  if (loading) return <Spinner />
  if (!user) return <Navigate to="/login" replace />
  if (role && !can(role)) return <Navigate to="/" replace />
  return children
}

export default function App() {
  useRipple()
  const { user, loading } = useAuth()
  const [needsSetup, setNeedsSetup] = useState<boolean | null>(null)

  useEffect(() => {
    api
      .get<{ needed: boolean }>('/api/setup/status')
      .then((r) => setNeedsSetup(r.needed))
      .catch(() => setNeedsSetup(false))
  }, [])

  const shell = (body: JSX.Element) => (
    <>
      <Backdrop />
      <Intro />
      {body}
    </>
  )

  if (needsSetup === null || loading) return shell(<Spinner />)
  if (needsSetup && !user) return shell(<Setup onDone={() => setNeedsSetup(false)} />)

  return shell(
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/auth/discord" element={<DiscordCallback />} />
      <Route
        element={
          <Guard>
            <Layout />
          </Guard>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="broadcast" element={<BroadcastPage />} />
        <Route path="servers" element={<Servers />} />
        <Route path="history" element={<History />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route
          path="developer"
          element={
            <Guard role="developer">
              <Developer />
            </Guard>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>,
  )
}
