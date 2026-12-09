export type Role = 'viewer' | 'broadcaster' | 'admin' | 'owner'
export type BroadcastStatus = 'pending' | 'countdown' | 'prepared' | 'sent' | 'failed' | 'cancelled'
export type SsoProvider = 'google' | 'microsoft' | 'discord'

export interface AuthProviders {
  google: { clientId: string } | null
  microsoft: { configured: boolean } | null
  discord: { configured: boolean } | null
  signup: boolean
  emailSignup: boolean
  appOnly: boolean
  inApp: boolean
}

export interface User {
  id: string
  username: string
  email?: string | null
  emailVerified?: boolean
  providers?: SsoProvider[]
  hasPassword?: boolean
  role: Role
  disabled?: boolean
  lastLoginAt?: string | null
}

export interface Broadcast {
  id: string
  senderId: string
  senderName: string
  message: string
  status: BroadcastStatus
  statusDetail: string | null
  createdAt: string
  sentAt: string | null
  deliveryMode: string | null
}

export interface Preset {
  id: string
  title: string
  message: string
  createdBy: string
  createdByName: string
}

export interface AgentInfo {
  id: string
  hostname: string | null
  version: string | null
  lastSeen: string | null
  connected: boolean
}

export interface AgentStatus {
  connected: boolean
  agents: AgentInfo[]
}

export interface UserSettings {
  notifications: { toasts: boolean; failuresOnly: boolean }
  appearance: { compact: boolean; reducedMotion: boolean }
}

export interface SettingsPatch {
  notifications?: Partial<UserSettings['notifications']>
  appearance?: Partial<UserSettings['appearance']>
}

export interface UpdateInfo {
  current: string
  latest: string | null
  available: boolean
  name: string | null
  downloadUrl: string | null
  pageUrl: string | null
  notes: string | null
  publishedAt: string | null
  error: string | null
}
