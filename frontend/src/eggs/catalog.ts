export type Rarity = 'Common' | 'Uncommon' | 'Rare' | 'Epic' | 'Legendary'
export type Category = 'Discoveries' | 'Hidden Secrets' | 'Legendary Secrets'

export interface AchievementDef {
  id: string
  name: string
  description: string
  hint: string
  category: Category
  rarity: Rarity
  icon: 'sparkle' | 'monitor' | 'clock' | 'layers' | 'terminal' | 'wifi' | 'plug' | 'key' | 'activity' | 'database' | 'shield' | 'trophy'
  reward: string
  symbol: string
  letter: string
  theme: string | null
}

export const ACHIEVEMENTS: AchievementDef[] = [
  { id: 'first_contact', name: 'First Contact', description: 'Clicked the Nexus logo seven times in a row.', hint: 'Click the logo. More than once.', category: 'Discoveries', rarity: 'Common', icon: 'sparkle', reward: 'A golden logo animation and the Golden Nexus theme.', symbol: '◇', letter: 'W', theme: 'golden' },
  { id: 'retro_revival', name: 'Retro Revival', description: 'Typed "retro" outside a text field.', hint: 'Type a word, but not inside a text field.', category: 'Discoveries', rarity: 'Common', icon: 'terminal', reward: 'A temporary retro computer interface and the Retro Revival theme.', symbol: '▣', letter: 'A', theme: 'retro' },
  { id: 'konami_secret', name: 'The Konami Secret', description: 'Entered the Konami code.', hint: 'A famous cheat code, made of arrow keys.', category: 'Discoveries', rarity: 'Uncommon', icon: 'key', reward: 'A retro Nexus startup animation.', symbol: '△', letter: 'L', theme: null },
  { id: 'curious_explorer', name: 'Curious Explorer', description: 'Clicked the version number in About ten times.', hint: 'Something in About can be clicked a lot.', category: 'Discoveries', rarity: 'Uncommon', icon: 'layers', reward: 'A developer credits screen.', symbol: '○', letter: 'T', theme: null },
  { id: 'developers_access', name: "Developer's Access", description: 'Opened the developer information panel.', hint: 'Three letters, typed outside a text field.', category: 'Hidden Secrets', rarity: 'Rare', icon: 'database', reward: 'A developer information panel with real status.', symbol: '▽', letter: 'E', theme: null },
  { id: 'hidden_frequency', name: 'The Hidden Frequency', description: 'Clicked the theme selector five times while Dark was selected.', hint: 'Settings, dark mode, the theme selector.', category: 'Hidden Secrets', rarity: 'Rare', icon: 'wifi', reward: 'The Nexus Aurora theme.', symbol: '◈', letter: 'R', theme: 'aurora' },
  { id: 'ghost_in_the_machine', name: 'Ghost in the Machine', description: 'Clicked the agent\'s connection status three times while connected.', hint: 'The agent has a connection status too.', category: 'Hidden Secrets', rarity: 'Rare', icon: 'plug', reward: 'An animation of both Nexus logos connecting and the Ghost Protocol theme.', symbol: '⬡', letter: 'A', theme: 'ghost' },
  { id: 'forgotten_message', name: 'The Forgotten Message', description: 'Held the copyright line in About for five seconds.', hint: 'Something in About needs patience.', category: 'Hidden Secrets', rarity: 'Epic', icon: 'clock', reward: 'A hidden developer message.', symbol: '✦', letter: 'N', theme: null },
  { id: 'the_matrix', name: 'The Matrix', description: 'Pressed three hidden key combinations in the right order.', hint: 'Three Shift+Alt combinations, in order. The film has a clue.', category: 'Legendary Secrets', rarity: 'Legendary', icon: 'activity', reward: 'A temporary Matrix interface and the Matrix theme.', symbol: '⌬', letter: 'D', theme: 'matrix' },
  { id: 'digital_archaeologist', name: 'Digital Archaeologist', description: 'Found the small marker next to the copyright line in About.', hint: 'Look closely at About.', category: 'Legendary Secrets', rarity: 'Legendary', icon: 'layers', reward: 'An interactive timeline and the Legacy theme.', symbol: '⧖', letter: 'Z', theme: 'legacy' },
  { id: 'beyond_the_application', name: 'Beyond the Application', description: 'Found one secret in the app and the other half in the agent.', hint: 'Two programs, one secret.', category: 'Legendary Secrets', rarity: 'Legendary', icon: 'shield', reward: 'A combined animation and the Beyond theme.', symbol: '⊹', letter: 'T', theme: 'beyond' },
  { id: 'digital_time_traveller', name: 'Digital Time Traveller', description: 'Opened the oldest version in About and picked the original logo.', hint: 'Look back at where it all began.', category: 'Legendary Secrets', rarity: 'Legendary', icon: 'clock', reward: 'The Nostalgia theme.', symbol: '⌛', letter: '', theme: 'nostalgia' },
  { id: 'final_secret', name: 'The Final Secret', description: 'Collected every symbol and entered the final code.', hint: 'Collect the others, then read what they spell.', category: 'Legendary Secrets', rarity: 'Legendary', icon: 'trophy', reward: 'The final animation and the golden badge The One Who Found Everything.', symbol: '', letter: '', theme: null },
]

export const BY_ID = Object.fromEntries(ACHIEVEMENTS.map((a) => [a.id, a])) as Record<string, AchievementDef>
export const FINAL_REQUIRES = ACHIEVEMENTS.filter((a) => a.id !== 'final_secret' && a.id !== 'digital_time_traveller')
export const CATEGORIES: Category[] = ['Discoveries', 'Hidden Secrets', 'Legendary Secrets']

export interface ThemeDef {
  id: string
  name: string
  description: string
  hint: string
  secret: boolean
  swatch: [string, string, string]
  unlockedBy?: string
}

export const THEMES: ThemeDef[] = [
  { id: 'normal', name: 'Normal', description: 'The standard Nexus Connect look.', hint: '', secret: false, swatch: ['#3a1d9a', '#7c54f0', '#ffd98a'] },
  { id: 'christmas', name: 'Christmas', description: 'Deep green, warm red and a little snow.', hint: '', secret: false, swatch: ['#0f3b2c', '#c8323c', '#f4e6b8'] },
  { id: 'aurora', name: 'Nexus Aurora', description: 'Soft purple and blue light.', hint: 'Settings, dark mode, the theme selector.', secret: true, swatch: ['#1b1b5e', '#4f6bff', '#b57bff'], unlockedBy: 'hidden_frequency' },
  { id: 'retro', name: 'Retro Revival', description: 'Amber text on a warm old monitor.', hint: 'Type a word, but not inside a text field.', secret: true, swatch: ['#1c1408', '#ffb000', '#7a5a14'], unlockedBy: 'retro_revival' },
  { id: 'matrix', name: 'Matrix', description: 'Dark, green and quietly digital.', hint: 'Three Shift+Alt combinations, in order.', secret: true, swatch: ['#02120a', '#18e06a', '#0a5a2e'], unlockedBy: 'the_matrix' },
  { id: 'golden', name: 'Golden Nexus', description: 'Black and gold.', hint: 'Make first contact.', secret: true, swatch: ['#0c0a06', '#e6b84a', '#7a5c14'], unlockedBy: 'first_contact' },
  { id: 'ghost', name: 'Ghost Protocol', description: 'Dark with cold cyan accents.', hint: 'The agent has a connection status too.', secret: true, swatch: ['#06141a', '#2ad4e8', '#0c4a57'], unlockedBy: 'ghost_in_the_machine' },
  { id: 'legacy', name: 'Legacy', description: 'The deep purple of the earlier Nexus Connect.', hint: 'Look closely at About.', secret: true, swatch: ['#1a0a4a', '#7a1ff0', '#4b12a8'], unlockedBy: 'digital_archaeologist' },
  { id: 'beyond', name: 'Beyond', description: 'A bright, spacious interface for two programs working as one.', hint: 'Two programs, one secret.', secret: true, swatch: ['#0b1030', '#7df0d3', '#ff7ad9'], unlockedBy: 'beyond_the_application' },
  { id: 'nostalgia', name: 'Nostalgia', description: 'The original Nexus look: navy, magenta and blue, with the first logo.', hint: 'Look back at where it all began.', secret: true, swatch: ['#01143c', '#ce1c97', '#254ccc'], unlockedBy: 'digital_time_traveller' },
]

export interface VersionEntry {
  id: string
  title: string
  detail: string
  date?: string
  oldest?: boolean
}

export const VERSION_HISTORY: VersionEntry[] = [
  { id: 'current', title: 'Nexus Connect 0.1.0', detail: 'Discord-first sign-in, two roles, the agent built into the app, a left sidebar and a Home page.', date: 'Dec 2026' },
  { id: 'redesign', title: 'Lavender redesign', detail: 'Frosted pill navigation, light type, amber glow, custom icons.', date: 'Dec 2026' },
  { id: 'purple', title: 'Back to the purple look', detail: 'The Halloween theme was removed and the original purple N logo came back.', date: 'Nov 2026' },
  { id: 'halloween', title: 'Halloween theme', detail: 'A seasonal look with its own logo and banner.', date: 'Oct 2026' },
  { id: 'first', title: 'First version of Nexus Connect', detail: 'The first commit and the v0.1.0 tag on GitHub.', date: 'Oct 2026', oldest: true },
]
