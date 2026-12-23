import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'

import { ApiError } from './api/client'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'

function createClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        // Retry only when the server could not be reached; other errors would repeat.
        retry: (failures, error) =>
          failures < 2 && error instanceof ApiError && error.code === 'NETWORK_ERROR',
      },
    },
  })
}

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(createClient)
  return (
    <QueryClientProvider client={client}>
      <ToastProvider>
        <AuthProvider>{children}</AuthProvider>
      </ToastProvider>
    </QueryClientProvider>
  )
}
