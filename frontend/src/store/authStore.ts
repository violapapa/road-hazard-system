import { create } from 'zustand'

import { authApi } from '../api/auth.api'
import type { TokenPair, User } from '../types/auth'
import { tokenSession } from './tokenSession'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  hydrated: boolean
  setHydrated: (value: boolean) => void
  setTokens: (tokens: TokenPair) => void
  login: (email: string, password: string) => Promise<User>
  restoreUser: () => Promise<void>
  logout: () => void
}

export const useAuthStore = create<AuthState>()((set, get) => ({
  user: null,
  accessToken: tokenSession.access,
  refreshToken: tokenSession.refresh,
  hydrated: true,
  setHydrated: (hydrated) => set({ hydrated }),
  setTokens: (tokens) => {
    tokenSession.set(tokens.access_token, tokens.refresh_token)
    set({
      accessToken: tokens.access_token,
      refreshToken: tokens.refresh_token,
    })
  },
  login: async (email, password) => {
    const tokens = await authApi.login(email, password)
    get().setTokens(tokens)
    const user = await authApi.me()
    set({ user })
    return user
  },
  restoreUser: async () => {
    if (!get().accessToken) return
    try {
      set({ user: await authApi.me() })
    } catch {
      get().logout()
    }
  },
  logout: () => {
    tokenSession.clear()
    set({ user: null, accessToken: null, refreshToken: null })
  },
}))
