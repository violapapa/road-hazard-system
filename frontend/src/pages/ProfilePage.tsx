import { FormEvent, useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'

import { profileApi } from '../api/profile.api'
import { useAuthStore } from '../store/authStore'

export function ProfilePage() {
  const { user, restoreUser } = useAuthStore()
  const updateProfile = useMutation({
    mutationFn: profileApi.updateProfile,
    onSuccess: () => restoreUser(),
  })
  const changePassword = useMutation({ mutationFn: profileApi.changePassword })

  useEffect(() => {
    if (changePassword.isSuccess) {
      const timer = window.setTimeout(() => changePassword.reset(), 5000)
      return () => window.clearTimeout(timer)
    }
  }, [changePassword])

  if (!user) return null

  function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const payload: Parameters<typeof profileApi.updateProfile>[0] = {
      name: String(data.get('name')),
      surname: String(data.get('surname')),
      email: String(data.get('email')),
    }
    if (user?.role === 'OPERATOR')
      payload.department = String(data.get('department') || '') || null
    updateProfile.mutate(payload)
  }

  function savePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const next = String(data.get('new_password'))
    if (next !== String(data.get('confirm_password'))) return
    changePassword.mutate(
      {
        current_password: String(data.get('current_password')),
        new_password: next,
      },
      { onSuccess: () => form.reset() },
    )
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Account settings</span>
          <h1>My profile</h1>
          <p>Maintain your identity, operational assignment, and password.</p>
        </div>
      </div>
      <div className="two-column">
        <form className="panel form-panel" onSubmit={saveProfile}>
          <h2>Personal information</h2>
          <div className="form-grid">
            <label>
              First name
              <input name="name" defaultValue={user.name} required />
            </label>
            <label>
              Surname
              <input name="surname" defaultValue={user.surname} required />
            </label>
          </div>
          <label>
            Email
            <input name="email" type="email" defaultValue={user.email} required />
          </label>
          {user.role === 'OPERATOR' && (
            <label>
              Department
              <input name="department" defaultValue={user.department ?? ''} />
            </label>
          )}
          {updateProfile.isError && <div className="alert error">Profile could not be updated.</div>}
          {updateProfile.isSuccess && <div className="alert success">Profile updated.</div>}
          <button className="button primary" disabled={updateProfile.isPending}>Save profile</button>
        </form>
        <form className="panel form-panel" onSubmit={savePassword}>
          <h2>Change password</h2>
          <label>
            Current password
            <input name="current_password" type="password" required />
          </label>
          <label>
            New password
            <input name="new_password" type="password" minLength={12} maxLength={72} required />
          </label>
          <label>
            Confirm new password
            <input name="confirm_password" type="password" minLength={12} maxLength={72} required />
          </label>
          {changePassword.isError && <div className="alert error">Password could not be changed.</div>}
          {changePassword.isSuccess && <div className="alert success">Password changed securely.</div>}
          <button className="button primary" disabled={changePassword.isPending}>Change password</button>
        </form>
      </div>
    </div>
  )
}
