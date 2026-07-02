import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'

import { tokenSession } from '../store/tokenSession'
import type { TokenPair } from '../types/auth'

interface RetryConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

export const api = axios.create({ baseURL: '/api/v1', timeout: 30_000 })

api.interceptors.request.use((config) => {
  const token = tokenSession.access
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(undefined, async (error: AxiosError) => {
  const config = error.config as RetryConfig | undefined
  const refreshToken = tokenSession.refresh
  if (
    error.response?.status !== 401 ||
    !config ||
    config._retry ||
    !refreshToken
  ) {
    return Promise.reject(error)
  }
  config._retry = true
  try {
    const response = await axios.post<TokenPair>('/api/v1/auth/refresh', {
      refresh_token: refreshToken,
    })
    tokenSession.set(response.data.access_token, response.data.refresh_token)
    config.headers.Authorization = `Bearer ${response.data.access_token}`
    return api(config)
  } catch (refreshError) {
    tokenSession.clear()
    return Promise.reject(refreshError)
  }
})
