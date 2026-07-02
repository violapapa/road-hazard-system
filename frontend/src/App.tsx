import { useEffect } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import { AppLayout } from './components/AppLayout'
import { RoleProtectedRoute } from './components/RoleProtectedRoute'
import { LoginPage } from './pages/LoginPage'
import { OperatorHistoryPage } from './pages/OperatorHistoryPage'
import { OperatorSupportPage } from './pages/OperatorSupportPage'
import { OperatorUploadPage } from './pages/OperatorUploadPage'
import { OperatorVehiclePage } from './pages/OperatorVehiclePage'
import { PlannerDashboardPage } from './pages/PlannerDashboardPage'
import { PlannerReportsPage } from './pages/PlannerReportsPage'
import { RegisterPage } from './pages/RegisterPage'
import { UnauthorizedPage } from './pages/UnauthorizedPage'
import { ProfilePage } from './pages/ProfilePage'
import { AdminUsersPage } from './pages/AdminUsersPage'
import { AdminZonesPage } from './pages/AdminZonesPage'
import { AdminConfigPage } from './pages/AdminConfigPage'
import { AdminTicketsPage } from './pages/AdminTicketsPage'
import { AdminAuditPage } from './pages/AdminAuditPage'
import { useAuthStore } from './store/authStore'
import type { UserRole } from './types/auth'

const homeByRole: Record<UserRole, string> = {
  OPERATOR: '/operator/upload',
  PLANNER: '/planner/dashboard',
  ADMIN: '/admin/users',
}

function RoleHome() {
  const { user, accessToken } = useAuthStore()
  if (!accessToken) return <Navigate to="/login" replace />
  if (!user) return <div className="loading-screen">Loading profile...</div>
  return <Navigate to={homeByRole[user.role]} replace />
}

export function App() {
  const { accessToken, restoreUser } = useAuthStore()

  useEffect(() => {
    if (accessToken) void restoreUser()
  }, [accessToken, restoreUser])

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />
      <Route element={<RoleProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route index element={<RoleHome />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route element={<RoleProtectedRoute roles={['OPERATOR']} />}>
            <Route path="operator/upload" element={<OperatorUploadPage />} />
            <Route path="operator/history" element={<OperatorHistoryPage />} />
            <Route path="operator/vehicle" element={<OperatorVehiclePage />} />
            <Route path="operator/support" element={<OperatorSupportPage />} />
          </Route>
          <Route element={<RoleProtectedRoute roles={['PLANNER']} />}>
            <Route
              path="planner/dashboard"
              element={<PlannerDashboardPage />}
            />
            <Route path="planner/reports" element={<PlannerReportsPage />} />
            <Route path="planner/support" element={<OperatorSupportPage />} />
          </Route>
          <Route element={<RoleProtectedRoute roles={['ADMIN']} />}>
            <Route path="admin/users" element={<AdminUsersPage />} />
            <Route path="admin/zones" element={<AdminZonesPage />} />
            <Route path="admin/config" element={<AdminConfigPage />} />
            <Route path="admin/tickets" element={<AdminTicketsPage />} />
            <Route path="admin/audit" element={<AdminAuditPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
