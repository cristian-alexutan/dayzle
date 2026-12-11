/**
 * Which locked message explains a refused request: a guest (`authentication_required`) is asked
 * to sign in, a user without a subscription (`insufficient_tier`) to subscribe. `null` for any
 * other error. The backend sends these two for what needs a subscription: the archive (a past
 * puzzle) and practice.
 */
export function lockedVariantFor(code: string | null): 'signIn' | 'subscribe' | null {
  if (code === 'authentication_required') return 'signIn'
  if (code === 'insufficient_tier') return 'subscribe'
  return null
}
