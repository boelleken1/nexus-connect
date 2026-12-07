export type Role = 'viewer' | 'broadcaster' | 'admin' | 'developer'
export type BroadcastType = 'announcement' | 'emergency' | 'information' | 'server_notice' | 'maintenance'
export type BroadcastStatus = 'draft' | 'pending' | 'countdown' | 'prepared' | 'sending' | 'sent' | 'failed' | 'cancelled'
export type Delivery = 'integration' | 'agent'
export type SsoProvider = 'google' | 'apple' | 'discord'

export interface AuthProviders {
  email: boolean
  google: { clientId: string } | null
  apple: { clientId: string; redirectUri: string } | null
  discord: { configured: boolean } | null
  signup: boolean
}

export interface User {
  id: string
  username: string
  email?: string | null
  providers?: SsoProvider[]
  hasPassword?: boolean
  role: Role
  serverIds: string[]
  disabled?: boolean
  lastLoginAt?: string | null
}

export interface Server {
  id: string
  name: string
  ehRef?: string | null
  maxPlayers: number
  online: boolean
  playerCount: number
  lastSeen: string | null
  lastChecked: string | null
  connectionState: string
  connectionDetail: string | null
  autoConnect: boolean
  delivery: Delivery
  commandTemplate?: string | null
}

export interface Broadcast {
  id: string
  serverId: string
  serverName: string
  senderId: string
  senderName: string
  type: BroadcastType
  message: string
  status: BroadcastStatus
  statusDetail: string | null
  createdAt: string
  sentAt: string | null
  scheduledFor: string | null
  deliveryMode: string | null
  delivery?: Delivery
  isTest?: boolean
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
