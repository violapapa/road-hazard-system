import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { adminApi } from '../api/admin.api'
import type { UserRole } from '../types/auth'

export function AdminUsersPage() {
  const queryClient = useQueryClient()
  const users = useQuery({ queryKey: ['admin-users'], queryFn: adminApi.users })
  const status = useMutation({
    mutationFn: ({ id, value }: { id: string; value: 'ACTIVE' | 'SUSPENDED' | 'DEACTIVATED' }) =>
      adminApi.setUserStatus(id, value),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ['admin-users'] }),
  })
  const role = useMutation({
    mutationFn: ({ id, value }: { id: string; value: UserRole }) =>
      adminApi.setUserRole(id, value),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ['admin-users'] }),
  })
  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Access control</span>
          <h1>User management</h1>
          <p>Roles and account state are enforced immediately by the API.</p>
        </div>
      </div>
      <section className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>User</th>
              <th>Role</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {users.data?.items.map((user) => (
              <tr key={user.id}>
                <td>
                  <strong>
                    {user.name} {user.surname}
                  </strong>
                  <br />
                  <small>{user.email}</small>
                </td>
                <td>
                  <select
                    aria-label={`Role for ${user.email}`}
                    value={user.role}
                    onChange={(event) =>
                      role.mutate({
                        id: user.id,
                        value: event.target.value as UserRole,
                      })
                    }
                  >
                    <option>OPERATOR</option>
                    <option>PLANNER</option>
                    <option>ADMIN</option>
                  </select>
                </td>
                <td>
                  <span className={`status-pill ${user.account_status === 'ACTIVE' ? 'low' : 'high'}`}>
                    {user.account_status}
                  </span>
                </td>
                <td>
                  <select
                    aria-label={`Account action for ${user.email}`}
                    value=""
                    disabled={user.account_status === 'DEACTIVATED' || status.isPending}
                    onChange={(event) => {
                      const value = event.target.value as 'ACTIVE' | 'SUSPENDED' | 'DEACTIVATED'
                      if (value !== 'DEACTIVATED' || window.confirm('Permanently deactivate this account? This cannot be undone.'))
                        status.mutate({ id: user.id, value })
                    }}
                  >
                    <option value="" disabled>
                      {user.account_status === 'DEACTIVATED' ? 'No actions available' : 'Choose action'}
                    </option>
                    <option value="ACTIVE" disabled={user.account_status === 'ACTIVE'}>
                      Activate
                    </option>
                    <option value="SUSPENDED" disabled={user.account_status === 'SUSPENDED'}>
                      Suspend
                    </option>
                    <option value="DEACTIVATED">Deactivate</option>
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
