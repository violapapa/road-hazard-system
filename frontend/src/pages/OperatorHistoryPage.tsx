import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { mediaApi } from '../api/media.api'
import type { VideoStatus } from '../types/media'

const label: Record<VideoStatus, string> = {
  PENDING: 'Queued',
  EXTRACTING: 'Extracting frames',
  INFERENCE: 'AI inference',
  COMPLETED: 'Completed',
  FAILED: 'Failed',
}

export function OperatorHistoryPage() {
  const queryClient = useQueryClient()
  const videos = useQuery({
    queryKey: ['videos'],
    queryFn: mediaApi.videos,
    refetchInterval: 3_000,
  })
  const remove = useMutation({
    mutationFn: mediaApi.removeVideo,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['videos'] }),
  })
  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Processing lifecycle</span>
          <h1>Upload history</h1>
          <p>
            Statuses refresh every three seconds while workers process your
            footage.
          </p>
        </div>
        <span className="limit-badge">{videos.data?.total ?? 0} uploads</span>
      </div>
      <section className="panel table-panel">
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Video</th>
                <th>Uploaded</th>
                <th>GPS</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {videos.data?.items.map((video) => (
                <tr key={video.id}>
                  <td>
                    <strong>{video.original_filename}</strong>
                    <small>
                      {(video.file_size_bytes / 1024 / 1024).toFixed(1)} MiB
                    </small>
                  </td>
                  <td>{new Date(video.uploaded_at).toLocaleString()}</td>
                  <td>
                    <span
                      className={`pill ${video.has_gps ? 'success' : 'warning'}`}
                    >
                      {video.has_gps ? 'Geolocated' : 'No GPS'}
                    </span>
                  </td>
                  <td>
                    <span
                      className={`status-dot ${video.current_status.toLowerCase()}`}
                    />
                    {label[video.current_status]}
                  </td>
                  <td>
                    <button
                      className="button danger-text"
                      onClick={() => {
                        if (
                          window.confirm(
                            'Remove this upload from your history? The analytical record remains intact.',
                          )
                        )
                          remove.mutate(video.id)
                      }}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!videos.data?.items.length && (
          <div className="empty-card">
            No uploads yet. Your first accepted video will appear here.
          </div>
        )}
      </section>
    </div>
  )
}
