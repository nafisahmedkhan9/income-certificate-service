import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

import * as api from '../api/auth'
import { setSessionLostHandler } from '../api/client'
import type { User } from '../types/api'
import { clearDrafts } from '../utils/drafts'

interface Auth {
  user: User | null
  isLoading: boolean
  error: unknown
  retry: () => void
  /** True when the session ended by itself, not by logging out. */
  expired: boolean
  /** True after choosing to log out. The next officer then starts at the dashboard. */
  loggedOut: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<Auth | null>(null)
const ME = ['me']

export function AuthProvider({ children }: { children: ReactNode }) {
  const client = useQueryClient()
  const [ending, setEnding] = useState<'expired' | 'logout' | null>(null)
  const me = useQuery({ queryKey: ME, queryFn: api.currentUser, staleTime: Infinity })

  useEffect(() => {
    setSessionLostHandler(() => {
      // Ignore the first check on arrival, when nobody was logged in yet.
      if (client.getQueryData(ME)) {
        setEnding('expired')
        client.setQueryData(ME, null)
      }
    })
    return () => setSessionLostHandler(() => {})
  }, [client])

  const value = useMemo<Auth>(() => {
    // Another officer may log in next, so nothing fetched for this one may remain.
    const forgetData = () => client.removeQueries({ predicate: (q) => q.queryKey[0] !== ME[0] })
    return {
      user: me.data ?? null,
      isLoading: me.isPending,
      error: me.error,
      retry: () => void me.refetch(),
      expired: ending === 'expired',
      loggedOut: ending === 'logout',
      login: async (email, password) => {
        const user = await api.login(email, password)
        forgetData()
        setEnding(null)
        client.setQueryData(ME, user)
      },
      logout: async () => {
        await api.logout()
        clearDrafts()
        setEnding('logout')
        client.setQueryData(ME, null)
        forgetData()
      },
    }
  }, [client, ending, me])

  return <AuthContext value={value}>{children}</AuthContext>
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside AuthProvider')
  return auth
}

/** For pages behind the login, where a user always exists. */
export function useCurrentUser(): User {
  const { user } = useAuth()
  if (!user) throw new Error('No user is logged in')
  return user
}
