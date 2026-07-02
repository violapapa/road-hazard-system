import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it } from 'vitest'

import { useAuthStore } from '../store/authStore'
import { RoleProtectedRoute } from './RoleProtectedRoute'

afterEach(() => useAuthStore.getState().logout())

describe('RoleProtectedRoute', () => {
  it('redirects an authenticated operator away from an admin route', () => {
    useAuthStore.setState({
      hydrated: true,
      accessToken: 'token',
      refreshToken: 'refresh',
      user: {
        id: '1',
        name: 'Ola',
        surname: 'Operator',
        email: 'ola@example.test',
        role: 'OPERATOR',
        is_active: true,
        account_status: 'ACTIVE',
        department: null,
      },
    })
    render(
      <MemoryRouter
        initialEntries={['/admin']}
        future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
      >
        <Routes>
          <Route element={<RoleProtectedRoute roles={['ADMIN']} />}>
            <Route path="/admin" element={<div>admin content</div>} />
          </Route>
          <Route path="/unauthorized" element={<div>access denied</div>} />
        </Routes>
      </MemoryRouter>,
    )
    expect(screen.getByText('access denied')).toBeInTheDocument()
    expect(screen.queryByText('admin content')).not.toBeInTheDocument()
  })
})
