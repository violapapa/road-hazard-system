import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { profileApi } from '../api/profile.api'
import { tokenSession } from '../store/tokenSession'

export function NotificationBell() {
  const [open, setOpen] = useState(false)
  const queryClient = useQueryClient()
  const { data } = useQuery({
    queryKey: ['notifications'],
    queryFn: profileApi.notifications,
    refetchInterval: 8_000,
  })
  const markRead = useMutation({
    mutationFn: profileApi.markRead,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })
  const unread = data?.items.filter((item) => !item.is_read).length ?? 0

  useEffect(() => {
    let socket: WebSocket | null = null
    let reconnect: number | undefined
    let stopped = false

    function connect() {
      const token = tokenSession.access
      if (!token || stopped) return
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      socket = new WebSocket(`${protocol}//${window.location.host}/api/v1/notifications/ws`)
      socket.addEventListener('open', () => socket?.send(JSON.stringify({ token })))
      socket.addEventListener('message', (event) => {
        const message = JSON.parse(String(event.data)) as { event?: string }
        if (message.event === 'notification')
          void queryClient.invalidateQueries({ queryKey: ['notifications'] })
      })
      socket.addEventListener('close', () => {
        if (!stopped) reconnect = window.setTimeout(connect, 2000)
      })
    }

    connect()
    return () => {
      stopped = true
      if (reconnect) window.clearTimeout(reconnect)
      socket?.close()
    }
  }, [queryClient])

  return (
    <div className="notification-wrap">
      <button
        className="icon-button"
        onClick={() => setOpen(!open)}
        aria-label="Notifications"
      >
        ♢{unread > 0 && <span className="notification-count">{unread}</span>}
      </button>
      {open && (
        <div className="notification-panel">
          <strong>Notifications</strong>
          {data?.items.length ? (
            data.items.slice(0, 6).map((item) => (
              <button
                key={item.id}
                className={`notification-item ${item.is_read ? '' : 'unread'}`}
                onClick={() => markRead.mutate(item.id)}
              >
                <span>{item.message}</span>
                <small>{new Date(item.created_at).toLocaleString()}</small>
              </button>
            ))
          ) : (
            <p className="muted">No notifications yet.</p>
          )}
        </div>
      )}
    </div>
  )
}
