import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { AuthProvider } from './lib/auth'
import { LiveProvider } from './lib/live'
import '@fontsource/outfit/latin-300.css'
import '@fontsource/outfit/latin-400.css'
import '@fontsource/outfit/latin-500.css'
import '@fontsource/outfit/latin-600.css'
import '@fontsource/ibm-plex-mono/latin-400.css'
import './index.css'
<<<<<<< HEAD
import './eggs/eggs.css'
import { applyTheme, storedTheme } from './lib/theme'
import { applySkin, storedSkin } from './eggs/skins'

applyTheme(storedTheme())
applySkin(storedSkin())
=======
import { applyTheme, storedTheme } from './lib/theme'

applyTheme(storedTheme())
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <LiveProvider>
          <App />
        </LiveProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
)
