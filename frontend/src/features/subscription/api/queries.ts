// TanStack Query hooks for the Subscription feature.
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'

import { activate, cancel, fetchStatus } from './endpoints'

const statusKey = ['subscription', 'status'] as const

export function useSubscriptionQuery() {
  return useQuery({ queryKey: statusKey, queryFn: fetchStatus, retry: false })
}

/** Activate or cancel. The response is the new status, and the archive opens or closes with it. */
export function useActivateMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: activate,
    onSuccess: (status) => {
      queryClient.setQueryData(statusKey, status)
      return queryClient.invalidateQueries({ queryKey: ['archive'] })
    },
  })
}

export function useCancelMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: cancel,
    onSuccess: (status) => {
      queryClient.setQueryData(statusKey, status)
      return queryClient.invalidateQueries({ queryKey: ['archive'] })
    },
  })
}
