import { FormEvent, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { authApi } from '../api/auth.api'
import { AuthShell } from '../components/AuthShell'

export function RegisterPage() {
  const navigate = useNavigate()
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const data = new FormData(event.currentTarget)
    try {
      await authApi.register({
        name: String(data.get('name')),
        surname: String(data.get('surname')),
        email: String(data.get('email')),
        password: String(data.get('password')),
        role: 'OPERATOR',
        department: String(data.get('department') || '') || undefined,
      })
      navigate('/login', { replace: true })
    } catch {
      setError(
        'Registration could not be completed. Check the fields or use another email.',
      )
    }
  }

  return (
    <AuthShell>
      <form className="auth-card auth-card-register" onSubmit={submit}>
        <div className="auth-card-heading">
          <span className="eyebrow">Operator registration</span>
          <h1>Create your account</h1>
          <p>Join the field team and start documenting safer roads.</p>
        </div>
        {error && <div className="alert error">{error}</div>}
        <div className="form-grid">
          <label>
            First name
            <input name="name" required />
          </label>
          <label>
            Surname
            <input name="surname" required />
          </label>
        </div>
        <label>
          Department
          <input name="department" placeholder="Road Operations" />
        </label>
        <label>
          Email address
          <input name="email" type="email" required />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={12}
            maxLength={72}
            required
          />
        </label>
        <button className="button primary">Create Operator account</button>
        <p className="auth-switch">
          Already registered? <Link to="/login">Sign in</Link>
        </p>
      </form>
    </AuthShell>
  )
}
