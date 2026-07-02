import { api } from './axiosInstance'
import type { TokenPair, User } from '../types/auth'

export const authApi = {
  login: async (email: string, password: string) =>
    (await api.post<TokenPair>('/auth/login', { email, password })).data,
  me: async () => (await api.get<User>('/users/me')).data,
  register: async (payload: {
    name: string
    surname: string
    email: string
    password: string
    role: 'OPERATOR'
    department?: string
  }) => (await api.post<User>('/auth/register', payload)).data,
}
