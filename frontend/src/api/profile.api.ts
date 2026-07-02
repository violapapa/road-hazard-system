import { api } from './axiosInstance'
import type { User } from '../types/auth'

export interface Preferences {
  dark_mode: boolean
  default_map_style: 'SATELLITE' | 'TOPOGRAPHIC' | null
  notifications_enabled: boolean
}

export interface NotificationItem {
  id: string
  type: string
  message: string
  is_read: boolean
  created_at: string
}

export const profileApi = {
  updateProfile: async (payload: {
    name?: string
    surname?: string
    email?: string
    department?: string | null
  }) => (await api.put<User>('/users/me', payload)).data,
  changePassword: async (payload: {
    current_password: string
    new_password: string
  }) => api.put('/users/me/password', payload),
  preferences: async () =>
    (await api.get<Preferences>('/users/me/preferences')).data,
  updatePreferences: async (payload: Partial<Preferences>) =>
    (await api.put<Preferences>('/users/me/preferences', payload)).data,
  notifications: async () =>
    (
      await api.get<{ items: NotificationItem[]; total: number }>(
        '/notifications/me',
      )
    ).data,
  markRead: async (id: string) => api.patch(`/notifications/${id}/read`),
}
