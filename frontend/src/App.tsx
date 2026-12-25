import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { api } from './lib/api'
import { useAuth } from './lib/auth'
import type { Role } from './lib/types'
import { Spinner } from './lib/ui'
import Layout from './components/Layout'
import { Backdrop, Intro, useRipple } from './components/Effects'
import { MinSize, SingleWindow } from './components/Guards'
import OAuthCallback from './pages/OAuthCallback'
import Login from './pages/Login'
import Setup from './pages/Setup'
import Home from './pages/Home'
import BroadcastPage from './pages/BroadcastPage'
import History from './pages/History'
import Achievements from './pages/Achievements'
import SettingsPage from './pages/SettingsPage'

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
  const [setupAllowed, setSetupAllowed] = useState(true)
  const [canJoin, setCanJoin] = useState(false)

  useEffect(() => {
    api
      .get<{ needed: boolean; allowed: boolean; canJoin?: boolean }>('/api/setup/status')
      .then((r) => {
        setNeedsSetup(r.needed)
        setSetupAllowed(r.allowed)
        setCanJoin(Boolean(r.canJoin))
      })
      .catch(() => setNeedsSetup(false))
  }, [])

  const shell = (body: JSX.Element) => (
    <SingleWindow>
      <MinSize>
        <Backdrop />
        <Intro />
        {body}
      </MinSize>
    </SingleWindow>
  )

  if (needsSetup === null || loading) return shell(<Spinner />)
  if (needsSetup && !user) return shell(<Setup allowed={setupAllowed} canJoin={canJoin} onDone={() => setNeedsSetup(false)} />)

  return shell(
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/auth/:provider" element={<OAuthCallback />} />
      <Route
        element={
          <Guard>
            <Layout />
          </Guard>
        }
      >
        <Route index element={<Home />} />
        <Route path="broadcast" element={<BroadcastPage />} />
        <Route path="history" element={<History />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="achievements" element={<Achievements />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>,
  )
}
