import { useQuery } from '@tanstack/react-query'
import { adminApi } from '../api/admin.api'

export function AdminAuditPage() {
  const audits = useQuery({
    queryKey: ['admin-audits'],
    queryFn: adminApi.audits,
    refetchInterval: 5_000,
  })
  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Append-only accountability</span>
          <h1>Audit log</h1>
          <p>Administrative changes refresh every five seconds.</p>
        </div>
        <span className="status-pill">{audits.data?.total ?? 0} events</span>
      </div>
      <section className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Action</th>
              <th>Actor</th>
              <th>Entity</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            {audits.data?.items.map((item) => (
              <tr key={item.id}>
                <td>{new Date(item.created_at).toLocaleString()}</td>
                <td>
                  <strong>{item.action}</strong>
                </td>
                <td>{item.user_id ?? 'SYSTEM'}</td>
                <td>
                  {item.entity_type ?? '—'} {item.entity_id ?? ''}
                </td>
                <td>
                  <code>{JSON.stringify(item.details)}</code>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
