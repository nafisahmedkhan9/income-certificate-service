import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import type { AIReview, FeedbackDecision } from '../types/api'
import { request } from './client'

// Under the applications key, so any change to an application also refreshes "outdated".
const key = (applicationId: number) => ['applications', 'ai', applicationId] as const

/** Newest first. */
export const useAIReviews = (applicationId: number, enabled = true) =>
  useQuery({
    queryKey: key(applicationId),
    queryFn: () => request<AIReview[]>(`/applications/${applicationId}/ai-reviews`),
    enabled,
  })

export function useAskAI(applicationId: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (language: string) =>
      request<AIReview>(`/applications/${applicationId}/ai-assist`, {
        method: 'POST',
        body: { language },
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['applications'] }),
  })
}

export function useFindingFeedback(reviewId: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ findingId, decision }: { findingId: string; decision: FeedbackDecision }) =>
      request(`/ai-reviews/${reviewId}/findings/${findingId}/feedback`, {
        method: 'PUT',
        body: { decision },
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['applications'] }),
  })
}
