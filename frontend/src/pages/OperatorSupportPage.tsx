import { FormEvent, useState } from 'react'
import { useMutation } from '@tanstack/react-query'

import { ticketsApi } from '../api/tickets.api'
import { useAuthStore } from '../store/authStore'

const MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024

export function OperatorSupportPage() {
  const role = useAuthStore((state) => state.user?.role)
  const [attachment, setAttachment] = useState<File | null>(null)
  const [error, setError] = useState('')
  const create = useMutation({ mutationFn: ticketsApi.create })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    if (attachment && attachment.size > MAX_ATTACHMENT_BYTES) {
      setError('Attachment must not exceed 5 MiB.')
      return
    }
    const form = event.currentTarget
    const data = new FormData(form)
    if (!attachment) data.delete('attachment')
    create.mutate(data, {
      onSuccess: () => {
        form.reset()
        setAttachment(null)
      },
    })
  }

  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">{role === 'PLANNER' ? 'Planner' : 'Operator'} support</span>
          <h1>Report a problem</h1>
          <p>
            Describe the issue and include evidence when it helps diagnosis.
          </p>
        </div>
      </div>
      <form className="panel form-grid" onSubmit={submit}>
        <label className="wide">
          Subject
          <input name="subject" minLength={3} maxLength={160} required />
        </label>
        <label className="wide">
          Description
          <textarea
            name="description"
            rows={7}
            minLength={10}
            maxLength={5000}
            required
          />
        </label>
        <label className="wide">
          Optional attachment (PDF, PNG, JPG, TXT, or LOG; maximum 5 MiB)
          <input
            name="attachment"
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.txt,.log"
            onChange={(event) => setAttachment(event.target.files?.[0] ?? null)}
          />
        </label>
        {error && <div className="alert error wide">{error}</div>}
        {create.isError && (
          <div className="alert error wide">
            The support request could not be submitted.
          </div>
        )}
        {create.isSuccess && (
          <div className="alert success wide">
            Ticket created. Reference: {create.data.id}
          </div>
        )}
        <div>
          <button className="button primary" disabled={create.isPending}>
            {create.isPending ? 'Submitting...' : 'Submit ticket'}
          </button>
        </div>
      </form>
    </div>
  )
}
