import { FormEvent, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import { AuthShell } from '../components/AuthShell'
import { useAuthStore } from '../store/authStore'

const homeByRole = {
  OPERATOR: '/operator/upload',
  PLANNER: '/planner/dashboard',
  ADMIN: '/admin/users',
}

export function LoginPage() {
  const login = useAuthStore((state) => state.login)
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const user = await login(email, password)
      const requested = (location.state as { from?: string } | null)?.from
      navigate(requested || homeByRole[user.role], { replace: true })
    } catch {
      setError('Email or password is incorrect, or the account is inactive.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthShell>
      <form className="auth-card" onSubmit={submit}>
        <div className="auth-card-heading">
          <span className="eyebrow">Secure operations portal</span>
          <h1>Welcome back</h1>
          <p>Sign in to continue to your workspace</p>
        </div>
        {error && <div className="alert error">{error}</div>}
        <label>
          Email address
          <input
            type="email"
            placeholder="name@organization.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            autoComplete="email"
          />
        </label>
        <label>
          Password
          <input
            type="password"
            placeholder="Enter your password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
        </label>
        <button className="button primary" disabled={loading}>
          {loading ? 'Signing in...' : 'Sign in'}
        </button>
        <p className="auth-switch">
          New field operator? <Link to="/register">Create an account</Link>
        </p>
      </form>
    </AuthShell>
  )
}
