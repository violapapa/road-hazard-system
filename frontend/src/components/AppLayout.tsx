import { useEffect } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'

import { profileApi } from '../api/profile.api'
import { useAuthStore } from '../store/authStore'
import { NotificationBell } from './NotificationBell'

const links = {
  OPERATOR: [
    ['/operator/upload', 'Upload footage'],
    ['/operator/history', 'Upload history'],
    ['/operator/vehicle', 'My vehicle'],
    ['/operator/support', 'Report a problem'],
  ],
  PLANNER: [
    ['/planner/dashboard', 'Risk dashboard'],
    ['/planner/reports', 'Priority reports'],
    ['/planner/support', 'Report a problem'],
  ],
  ADMIN: [
    ['/admin/users', 'User management'],
    ['/admin/zones', 'Planning zones'],
    ['/admin/config', 'AI configuration'],
    ['/admin/tickets', 'Support tickets'],
    ['/admin/audit', 'Audit log'],
  ],
} as const

export function AppLayout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const preferences = useQuery({
    queryKey: ['preferences'],
    queryFn: profileApi.preferences,
  })
  const updatePreferences = useMutation({
    mutationFn: profileApi.updatePreferences,
    onSuccess: (data) => {
      document.documentElement.classList.toggle('dark', data.dark_mode)
      void preferences.refetch()
    },
  })

  useEffect(() => {
    document.documentElement.classList.toggle(
      'dark',
      preferences.data?.dark_mode ?? false,
    )
  }, [preferences.data?.dark_mode])

  if (!user) return null

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span>RH</span>
          <div>
            Road Hazard<small>Detection operations</small>
          </div>
        </div>
        <div className="role-chip">{user.role.toLowerCase()}</div>
        <nav>
          <NavLink to="/profile">My profile</NavLink>
          {links[user.role].map(([path, label]) => (
            <NavLink key={path} to={path}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <small>Signed in as</small>
          <strong>
            {user.name} {user.surname}
          </strong>
          <span>{user.email}</span>
        </div>
      </aside>
      <main className="main-column">
        <header className="topbar">
          <div>
            <span className="eyebrow">Municipal road network</span>
            <strong>Hazard operations center</strong>
          </div>
          <div className="topbar-actions">
            <button
              className="icon-button"
              aria-label="Toggle dark mode"
              onClick={() =>
                updatePreferences.mutate({
                  dark_mode: !(preferences.data?.dark_mode ?? false),
                })
              }
            >
              ◐
            </button>
            <NotificationBell />
            <button
              className="button ghost"
              onClick={() => {
                logout()
                navigate('/login')
              }}
            >
              Sign out
            </button>
          </div>
        </header>
        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
