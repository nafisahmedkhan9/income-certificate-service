import type { User } from '../types/api'
import { ApiError, request } from './client'

export const login = (email: string, password: string) =>
  request<User>('/auth/login', { method: 'POST', body: { email, password } })

export const logout = () => request<void>('/auth/logout', { method: 'POST' })

/** The current officer, or null if nobody is logged in. */
export async function currentUser(): Promise<User | null> {
  try {
    return await request<User>('/auth/me')
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  }
}
