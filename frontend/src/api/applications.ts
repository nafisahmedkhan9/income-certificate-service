import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
  type QueryClient,
} from '@tanstack/react-query'

import type {
  ApplicationDetail,
  ApplicationInput,
  ApplicationPage,
  ApplicationSummary,
  DashboardSummary,
  DocumentCategory,
  DocumentRecord,
  HistoryEvent,
  ReportMetrics,
  VerificationStatus,
  WorkflowAction,
} from '../types/api'
import { request, toQuery } from './client'

export type SearchParams = Record<string, string | number | string[] | undefined>

/** All application data lives under these keys, so one change can refresh everything. */
const keys = {
  all: ['applications'] as const,
  search: (params: SearchParams) => ['applications', 'search', params] as const,
  detail: (id: number) => ['applications', 'detail', id] as const,
  history: (id: number) => ['applications', 'history', id] as const,
}

function refresh(client: QueryClient, detail?: ApplicationDetail) {
  if (detail) client.setQueryData(keys.detail(detail.id), detail)
  return client.invalidateQueries({ queryKey: keys.all })
}

export const useSearch = (params: SearchParams) =>
  useQuery({
    queryKey: keys.search(params),
    queryFn: ({ signal }) => request<ApplicationPage>(`/applications${toQuery(params)}`, { signal }),
    placeholderData: keepPreviousData,
  })

export const useFilterOptions = () =>
  useQuery({
    queryKey: [...keys.all, 'filter-options'],
    queryFn: () => request<{ talukas: string[]; villages: string[] }>('/applications/filter-options'),
  })

export const useApplication = (id: number) =>
  useQuery({
    queryKey: keys.detail(id),
    queryFn: () => request<ApplicationDetail>(`/applications/${id}`),
  })

export const useHistory = (id: number) =>
  useQuery({
    queryKey: keys.history(id),
    queryFn: () => request<HistoryEvent[]>(`/applications/${id}/history`),
  })

export const useDashboard = () =>
  useQuery({
    queryKey: [...keys.all, 'dashboard'],
    queryFn: () => request<DashboardSummary>('/dashboard/summary'),
  })

export const usePriorityQueue = () =>
  useQuery({
    queryKey: [...keys.all, 'priority'],
    queryFn: () => request<ApplicationSummary[]>('/dashboard/priority-applications'),
  })

export const useReport = (from: string, to: string) =>
  useQuery({
    queryKey: [...keys.all, 'report', from, to],
    queryFn: () => request<ReportMetrics>(`/reports/metrics${toQuery({ from, to })}`),
    placeholderData: keepPreviousData,
  })

export function useRefreshApplications() {
  const client = useQueryClient()
  return () => refresh(client)
}

export function useRegister() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: ApplicationInput) =>
      request<ApplicationDetail>('/applications', { method: 'POST', body }),
    onSuccess: (detail) => refresh(client, detail),
  })
}

export function useUpdateApplication(id: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: ApplicationInput & { version: number }) =>
      request<ApplicationDetail>(`/applications/${id}`, { method: 'PUT', body }),
    onSuccess: (detail) => refresh(client, detail),
  })
}

export interface WorkflowRequest {
  action: WorkflowAction
  body: {
    version: number
    remarks?: string
    reason?: string
    acknowledge_unresolved?: boolean
    changes?: ApplicationInput
  }
}

export function useWorkflow(id: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ action, body }: WorkflowRequest) =>
      request<ApplicationDetail>(`/applications/${id}/${action.replace('_', '-')}`, {
        method: 'POST',
        body,
      }),
    onSuccess: (detail) => refresh(client, detail),
  })
}

export interface UploadRequest {
  file: File
  category: DocumentCategory
  documentType: string
  replacesId?: number
}

export function useUploadDocument(applicationId: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ file, category, documentType, replacesId }: UploadRequest) => {
      const form = new FormData()
      form.set('file', file)
      form.set('category', category)
      form.set('document_type', documentType)
      if (replacesId !== undefined) form.set('replaces_document_id', String(replacesId))
      return request<DocumentRecord>(`/applications/${applicationId}/documents`, {
        method: 'POST',
        form,
      })
    },
    onSuccess: () => refresh(client),
  })
}

export function useVerifyDocument() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number; status: VerificationStatus; remarks: string | null }) =>
      request<DocumentRecord>(`/documents/${id}/verify`, { method: 'PUT', body }),
    onSuccess: () => refresh(client),
  })
}
