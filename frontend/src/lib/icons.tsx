import { useId } from 'react'
import type { ReactNode, SVGProps } from 'react'

export interface IconProps extends Omit<SVGProps<SVGSVGElement>, 'children'> {
  size?: number
}

function make(name: string, body: ReactNode) {
  const Icon = ({ size = 18, className, ...rest }: IconProps) => (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
      focusable="false"
      {...rest}
    >
      {body}
    </svg>
  )
  Icon.displayName = name
  return Icon
}

export const Dashboard = make('Dashboard', (
  <>
    <rect x="3.5" y="3.5" width="7" height="9" rx="2" />
    <rect x="13.5" y="3.5" width="7" height="5" rx="2" />
    <rect x="13.5" y="11.5" width="7" height="9" rx="2" />
    <rect x="3.5" y="15.5" width="7" height="5" rx="2" />
  </>
))
export const LayoutDashboard = Dashboard

export const Radio = make('Radio', (
  <>
    <circle cx="12" cy="12" r="2.2" />
    <path d="M7.6 7.6a6.2 6.2 0 0 0 0 8.8M16.4 7.6a6.2 6.2 0 0 1 0 8.8" />
    <path d="M4.6 4.6a10.4 10.4 0 0 0 0 14.8M19.4 4.6a10.4 10.4 0 0 1 0 14.8" />
  </>
))

export const Server = make('Server', (
  <>
    <rect x="3.5" y="4" width="17" height="6.5" rx="2.2" />
    <rect x="3.5" y="13.5" width="17" height="6.5" rx="2.2" />
    <path d="M7.5 7.25h.01M7.5 16.75h.01M11 7.25h5.5M11 16.75h5.5" />
  </>
))

export const History = make('History', (
  <>
    <path d="M4 12a8 8 0 1 0 2.6-5.9" />
    <path d="M4 4.5v3.8h3.8" />
    <path d="M12 7.8V12l2.8 1.8" />
  </>
))

export const Settings = make('Settings', (
  <>
    <path d="M4 7h9M17 7h3M4 17h3M11 17h9" />
    <circle cx="15" cy="7" r="2.2" />
    <circle cx="9" cy="17" r="2.2" />
  </>
))

export const TerminalSquare = make('TerminalSquare', (
  <>
    <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
    <path d="m8 9.5 3 2.5-3 2.5M13 15h3.5" />
  </>
))

export const LogOut = make('LogOut', (
  <>
    <path d="M10 4.5H7.5A3 3 0 0 0 4.5 7.5v9a3 3 0 0 0 3 3H10" />
    <path d="M15 8.2 19 12l-4 3.8M19 12H9.5" />
  </>
))

export const Monitor = make('Monitor', (
  <>
    <rect x="3.5" y="4.5" width="17" height="11" rx="2.5" />
    <path d="M9 19.5h6M12 15.5v4" />
  </>
))

export const Pencil = make('Pencil', (
  <>
    <path d="M5 19l.8-3.6L15.7 5.5a2 2 0 0 1 2.8 0l0 0a2 2 0 0 1 0 2.8L8.6 18.2 5 19z" />
    <path d="m14 7.2 2.8 2.8" />
  </>
))

export const Plug = make('Plug', (
  <>
    <path d="M9 3.5v4.5M15 3.5v4.5" />
    <path d="M6.5 8h11v3.2a5.5 5.5 0 0 1-11 0V8z" />
    <path d="M12 16.7v3.8" />
  </>
))

export const Unplug = make('Unplug', (
  <>
    <path d="M9 3.5v3M15 3.5v3" />
    <path d="M6.5 7.5h11v3.2a5.5 5.5 0 0 1-11 0V7.5z" />
    <path d="M12 16.2v4.3M3.5 3.5l17 17" />
  </>
))

export const Plus = make('Plus', <path d="M12 5v14M5 12h14" />)

export const Search = make('Search', (
  <>
    <circle cx="10.8" cy="10.8" r="6.3" />
    <path d="m15.6 15.6 4.4 4.4" />
  </>
))

export const Send = make('Send', (
  <>
    <path d="M20.5 3.5 10.2 13.8" />
    <path d="M20.5 3.5 14 20.5l-3.8-6.7L3.5 10 20.5 3.5z" />
  </>
))

export const ShieldCheck = make('ShieldCheck', (
  <>
    <path d="M12 3.5 5 6v5.6c0 4.2 2.8 7.4 7 8.9 4.2-1.5 7-4.7 7-8.9V6l-7-2.5z" />
    <path d="m8.8 12.2 2.3 2.3 4.3-4.6" />
  </>
))

export const Trash2 = make('Trash2', (
  <>
    <path d="M4.5 7h15M9.5 7V4.8c0-.7.5-1.3 1.2-1.3h2.6c.7 0 1.2.6 1.2 1.3V7" />
    <path d="M6.5 7l.8 11.2a2 2 0 0 0 2 1.8h5.4a2 2 0 0 0 2-1.8L17.5 7" />
    <path d="M10.2 11v5M13.8 11v5" />
  </>
))

export const UserPlus = make('UserPlus', (
  <>
    <circle cx="9.5" cy="8.5" r="3.5" />
    <path d="M3.5 19.5c.6-3.3 3-5 6-5s5.4 1.7 6 5" />
    <path d="M18.5 8.5v5M16 11h5" />
  </>
))

export const KeyRound = make('KeyRound', (
  <>
    <circle cx="8" cy="15.5" r="4" />
    <path d="m11 12.5 8-8M16.2 7.3l2.5 2.5M14 9.5l2 2" />
  </>
))

export const Wifi = make('Wifi', (
  <>
    <path d="M3.5 9.5a12 12 0 0 1 17 0M6.5 12.8a7.7 7.7 0 0 1 11 0M9.4 16a3.6 3.6 0 0 1 5.2 0" />
    <path d="M12 19.3h.01" />
  </>
))

export const Activity = make('Activity', <path d="M3 12h4l2.5-6.5 4.5 13 2.5-6.5H21" />)

export const Database = make('Database', (
  <>
    <ellipse cx="12" cy="6" rx="7.5" ry="2.8" />
    <path d="M4.5 6v6c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8V6" />
    <path d="M4.5 12v6c0 1.5 3.4 2.8 7.5 2.8s7.5-1.3 7.5-2.8v-6" />
  </>
))

export const X = make('X', <path d="m6 6 12 12M18 6 6 18" />)

export const XCircle = make('XCircle', (
  <>
    <circle cx="12" cy="12" r="8.5" />
    <path d="m9 9 6 6M15 9l-6 6" />
  </>
))

export const AlertTriangle = make('AlertTriangle', (
  <>
    <path d="M10.4 4.6 3.6 16.4A1.8 1.8 0 0 0 5.2 19h13.6a1.8 1.8 0 0 0 1.6-2.6L13.6 4.6a1.8 1.8 0 0 0-3.2 0z" />
    <path d="M12 9.5v4M12 16.4h.01" />
  </>
))

export const Check = make('Check', <path d="m5 12.5 4.5 4.5L19 7.5" />)

export const ArrowRight = make('ArrowRight', <path d="M5 12h14M13 6l6 6-6 6" />)

export const Headset = make('Headset', (
  <>
    <path d="M4.5 14v-2a7.5 7.5 0 0 1 15 0v2" />
    <rect x="3.5" y="13.5" width="4" height="6" rx="1.8" />
    <rect x="16.5" y="13.5" width="4" height="6" rx="1.8" />
  </>
))

export const Clock = make('Clock', (
  <>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 7.5V12l3 2" />
  </>
))

export const Layers = make('Layers', (
  <>
    <path d="m12 4 8.5 4.5L12 13 3.5 8.5 12 4z" />
    <path d="m3.5 12.5 8.5 4.5 8.5-4.5M3.5 16.5 12 21l8.5-4.5" />
  </>
))

export const Mail = make('Mail', (
  <>
    <rect x="3.5" y="5.5" width="17" height="13" rx="3" />
    <path d="m4.5 8 7.5 5.5L19.5 8" />
  </>
))

export const Loader2 = ({ size = 18, className = '', ...rest }: IconProps) => (
  <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" className={className} aria-hidden="true" focusable="false" {...rest}>
    <circle cx="12" cy="12" r="8.5" opacity=".25" />
    <path d="M12 3.5a8.5 8.5 0 0 1 8.5 8.5" />
  </svg>
)

export const Eye = make('Eye', (
  <>
    <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z" />
    <circle cx="12" cy="12" r="3" />
  </>
))

export const EyeOff = make('EyeOff', (
  <>
    <path d="M9.9 5.7A9.6 9.6 0 0 1 12 5.5c6 0 9.5 6.5 9.5 6.5a16 16 0 0 1-2.6 3.4M6.5 7.2A15.6 15.6 0 0 0 2.5 12S6 18.5 12 18.5a9.4 9.4 0 0 0 4-.9" />
    <path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" />
    <path d="m3 3 18 18" />
  </>
))

export const Play = make('Play', <path d="M7 4.8v14.4a.6.6 0 0 0 .9.5l11.6-7.2a.6.6 0 0 0 0-1L7.9 4.3a.6.6 0 0 0-.9.5Z" />)


export function Google({ size = 18, className }: IconProps) {
  return (
    <svg viewBox="0 0 48 48" width={size} height={size} className={className} aria-hidden="true" focusable="false">
      <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.1C12.4 13.6 17.7 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.5 5.8c4.4-4.1 7.1-10.1 7.1-17.5z" />
      <path fill="#FBBC05" d="M10.5 28.7a14.5 14.5 0 0 1 0-9.4l-7.9-6.1a24 24 0 0 0 0 21.6l7.9-6.1z" />
      <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.3-8.4 2.3-6.3 0-11.6-4.1-13.5-9.8l-7.9 6.1C6.5 42.6 14.6 48 24 48z" />
    </svg>
  )
}

export function Discord({ size = 18, className }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="currentColor" className={className} aria-hidden="true" focusable="false">
      <path d="M19.3 5.4A16.6 16.6 0 0 0 15.2 4.1l-.2.4a15.4 15.4 0 0 0-6 0l-.2-.4a16.6 16.6 0 0 0-4.1 1.3C2.1 9.2 1.4 12.9 1.7 16.6a16.7 16.7 0 0 0 5 2.5l1.1-1.7a10.8 10.8 0 0 1-1.7-.8l.4-.3a11.9 11.9 0 0 0 10.2 0l.4.3c-.5.3-1.1.6-1.7.8l1.1 1.7a16.6 16.6 0 0 0 5-2.5c.4-4.3-.7-8-3.1-11.2zM8.7 14.3c-1 0-1.8-.9-1.8-2s.8-2 1.8-2 1.8.9 1.8 2-.8 2-1.8 2zm6.6 0c-1 0-1.8-.9-1.8-2s.8-2 1.8-2 1.8.9 1.8 2-.8 2-1.8 2z" />
    </svg>
  )
}


export function NexusIcon({ size = 18, className, ...rest }: IconProps) {
  return (
    <svg viewBox="187 183 360 360" width={size} height={size} fill="currentColor" className={className} aria-hidden="true" focusable="false" {...rest}>
      <polygon points="283,279 214,473 291,472 320,387" />
      <polygon points="521,253 443,253 413,339 451,446" />
      <polygon points="292,253 365,472 441,473 368,253" />
    </svg>
  )
}

export const Sun = make('Sun', (
  <>
    <circle cx="12" cy="12" r="4" />
    <path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4" />
  </>
))

export const Moon = make('Moon', <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" />)

export const Copy = make('Copy', (
  <>
    <rect x="8.5" y="8.5" width="11" height="11" rx="2.5" />
    <path d="M15.5 8.5v-2a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h2" />
  </>
))

export const ImagePlus = make('ImagePlus', (
  <>
    <rect x="3.5" y="4.5" width="17" height="15" rx="3" />
    <circle cx="9" cy="10" r="1.6" />
    <path d="m4 17 5-4.5 3.5 3 3-2.5 4 3.5" />
  </>
))

<<<<<<< HEAD

export const Trophy = make('Trophy', (
  <>
    <path d="M8 4h8v5a4 4 0 0 1-8 0V4zM8 6H5v1.5A3 3 0 0 0 8 10.5M16 6h3v1.5a3 3 0 0 1-3 3M12 13v4M8.5 20h7M10 17h4" />
  </>
))

export const Lock = make('Lock', (
  <>
    <rect x="5" y="10.5" width="14" height="9.5" rx="2.2" />
    <path d="M8.2 10.5V8a3.8 3.8 0 0 1 7.6 0v2.5" />
  </>
))

export const Sparkle = make('Sparkle', <path d="M12 3.5 14 10l6.5 2-6.5 2-2 6.5-2-6.5-6.5-2 6.5-2z" />)
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
