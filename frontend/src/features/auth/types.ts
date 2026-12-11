// Types of the Auth (Google login, guest identity, route guards) feature.

export interface UserProfile {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  display_name: string
  is_subscriber: boolean
  /** What the account can use: `subscriber` and `admin` can play the archive. */
  tier: 'user' | 'subscriber' | 'admin'
}

export interface SessionState {
  is_authenticated: boolean
  guest_id: string
  user: UserProfile | null
}
