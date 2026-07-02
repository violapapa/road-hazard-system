import { Link } from 'react-router-dom'

export function UnauthorizedPage() {
  return (
    <div className="centered-state">
      <span className="status-code">403</span>
      <h1>This workspace is outside your role.</h1>
      <p>
        Your account is valid, but this module requires different permissions.
      </p>
      <Link className="button primary" to="/">
        Return to your dashboard
      </Link>
    </div>
  )
}
