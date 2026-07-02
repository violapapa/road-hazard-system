const ACCESS_TOKEN_KEY = 'road-hazard-access-token'
const REFRESH_TOKEN_KEY = 'road-hazard-refresh-token'

export const tokenSession = {
  get access() {
    return sessionStorage.getItem(ACCESS_TOKEN_KEY)
  },
  get refresh() {
    return sessionStorage.getItem(REFRESH_TOKEN_KEY)
  },
  set(accessToken: string, refreshToken: string) {
    sessionStorage.setItem(ACCESS_TOKEN_KEY, accessToken)
    sessionStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
  },
  clear() {
    sessionStorage.removeItem(ACCESS_TOKEN_KEY)
    sessionStorage.removeItem(REFRESH_TOKEN_KEY)
  },
}
