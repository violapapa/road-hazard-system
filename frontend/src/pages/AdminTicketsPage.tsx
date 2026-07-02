import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { adminApi, type Ticket } from '../api/admin.api'

export function AdminTicketsPage() {
  const client = useQueryClient()
  const tickets = useQuery({
    queryKey: ['admin-tickets'],
    queryFn: adminApi.tickets,
  })
  const status = useMutation({
    mutationFn: ({ id, value }: { id: string; value: Ticket['status'] }) =>
      adminApi.setTicketStatus(id, value),
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-tickets'] }),
  })
  const archive = useMutation({
    mutationFn: adminApi.archiveTicket,
    onSuccess: () => client.invalidateQueries({ queryKey: ['admin-tickets'] }),
  })
  const attachment = useMutation({
    mutationFn: async (ticket: Ticket) => ({
      blob: await adminApi.ticketAttachment(ticket.id),
      filename: `ticket-${ticket.id}-attachment`,
    }),
    onSuccess: ({ blob, filename }) => {
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      link.click()
      URL.revokeObjectURL(url)
    },
  })

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Support workflow</span>
          <h1>Support tickets</h1>
          <p>Review tickets sequentially and archive completed work.</p>
        </div>
      </div>
      <section className="panel table-wrap">
        <table>
          <thead>
            <tr>
              <th>Ticket</th>
              <th>Reporter</th>
              <th>Created</th>
              <th>Status</th>
              <th>Attachment</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {tickets.data?.items.map((ticket) => (
              <tr key={ticket.id}>
                <td>
                  <strong>{ticket.subject}</strong>
                  <br />
                  <small>{ticket.description}</small>
                </td>
                <td>
                  <strong>{ticket.reporter_name}</strong>
                  <br />
                  <small>{ticket.reporter_role} · {ticket.reporter_id}</small>
                </td>
                <td>{new Date(ticket.created_at).toLocaleString()}</td>
                <td>
                  <select
                    value={ticket.status}
                    onChange={(event) =>
                      status.mutate({
                        id: ticket.id,
                        value: event.target.value as Ticket['status'],
                      })
                    }
                  >
                    <option disabled={ticket.status !== 'OPEN'}>OPEN</option>
                    <option disabled={ticket.status === 'RESOLVED'}>
                      IN_REVIEW
                    </option>
                    <option disabled={ticket.status === 'OPEN'}>
                      RESOLVED
                    </option>
                  </select>
                </td>
                <td>
                  {ticket.has_attachment ? (
                    <button className="button ghost" onClick={() => attachment.mutate(ticket)}>
                      Download evidence
                    </button>
                  ) : 'None'}
                </td>
                <td>
                  <button
                    className="button danger"
                    disabled={ticket.status !== 'RESOLVED'}
                    onClick={() => archive.mutate(ticket.id)}
                  >
                    Archive
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
