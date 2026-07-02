import { Navigate, Outlet } from 'react-router-dom'

import { useAuthStore } from '../store/authStore'
import type { UserRole } from '../types/auth'

export function RoleProtectedRoute({ roles }: { roles?: UserRole[] }) {
  const { user, accessToken, hydrated } = useAuthStore()
  if (!hydrated)
    return <div className="loading-screen">Restoring secure session…</div>
  if (!accessToken) return <Navigate to="/login" replace />
  if (!user) return <div className="loading-screen">Loading profile…</div>
  if (roles && !roles.includes(user.role))
    return <Navigate to="/unauthorized" replace />
  return <Outlet />
}
