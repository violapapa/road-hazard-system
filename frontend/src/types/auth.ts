export type UserRole = 'OPERATOR' | 'PLANNER' | 'ADMIN'

export interface User {
  id: string
  name: string
  surname: string
  email: string
  role: UserRole
  is_active: boolean
  account_status: 'ACTIVE' | 'SUSPENDED' | 'DEACTIVATED'
  department: string | null
}

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
  expires_in: number
}
