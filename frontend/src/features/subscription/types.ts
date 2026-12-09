// Types of the Subscription feature.

export interface SubscriptionStatus {
  is_subscriber: boolean
  tier: 'user' | 'subscriber' | 'admin'
  has_archive_access: boolean
}
