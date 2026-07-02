import { FormEvent, useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import { mediaApi } from '../api/media.api'

const MAX_BYTES = 500 * 1024 * 1024

export function OperatorUploadPage() {
  const vehicles = useQuery({
    queryKey: ['vehicles'],
    queryFn: mediaApi.vehicles,
  })
  const [video, setVideo] = useState<File | null>(null)
  const [telemetry, setTelemetry] = useState<File | null>(null)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!video || video.name.toLowerCase().endsWith('.mp4') === false)
      return setError('Choose an MP4 video.')
    if (video.size > MAX_BYTES)
      return setError('The video exceeds the 500 MiB limit.')
    if (telemetry && !telemetry.name.toLowerCase().endsWith('.gpx'))
      return setError('Telemetry must be a GPX file.')
    const form = new FormData()
    form.append('video', video)
    if (telemetry) form.append('telemetry', telemetry)
    const vehicle = new FormData(event.currentTarget).get('vehicle_id')
    if (vehicle) form.append('vehicle_id', String(vehicle))
    try {
      const result = await mediaApi.upload(form, setProgress)
      setMessage(result.warning || 'Upload accepted. Processing has started.')
    } catch {
      setError(
        'Upload failed validation or the processing broker is unavailable.',
      )
    }
  }
  return (
    <div>
      <div className="page-heading">
        <div>
          <span className="eyebrow">SD-01 · Producer</span>
          <h1>Upload road footage</h1>
          <p>
            Files are validated, stored securely, and delegated to the
            asynchronous worker.
          </p>
        </div>
        <span className="limit-badge">Maximum 500 MiB</span>
      </div>
      <form className="panel upload-panel" onSubmit={submit}>
        <div className="drop-grid">
          <label className="file-drop">
            <span className="file-icon">MP4</span>
            <strong>{video?.name || 'Choose dashcam video'}</strong>
            <small>
              {video
                ? `${(video.size / 1024 / 1024).toFixed(1)} MiB`
                : 'Required · .mp4'}
            </small>
            <input
              type="file"
              accept="video/mp4,.mp4"
              onChange={(event) => setVideo(event.target.files?.[0] || null)}
            />
          </label>
          <label className="file-drop secondary">
            <span className="file-icon">GPX</span>
            <strong>{telemetry?.name || 'Add GPS telemetry'}</strong>
            <small>Optional · .gpx</small>
            <input
              type="file"
              accept=".gpx,application/gpx+xml"
              onChange={(event) =>
                setTelemetry(event.target.files?.[0] || null)
              }
            />
          </label>
        </div>
        {!telemetry && (
          <div className="alert warning">
            <strong>Location warning</strong> Hazards will be detected, but they
            will not be geolocated or displayed on the heatmap without GPX
            telemetry.
          </div>
        )}
        <label>
          Vehicle calibration
          <select name="vehicle_id" defaultValue="">
            <option value="">No vehicle selected</option>
            {vehicles.data
              ?.filter((item) => item.is_active)
              .map((item) => (
                <option value={item.id} key={item.id}>
                  {item.plate_number}
                </option>
              ))}
          </select>
        </label>
        {progress > 0 && (
          <div className="progress-row">
            <div className="progress-track">
              <span style={{ width: `${progress}%` }} />
            </div>
            <strong>{progress}%</strong>
          </div>
        )}
        {error && <div className="alert error">{error}</div>}
        {message && <div className="alert success">{message}</div>}
        <button
          className="button primary"
          disabled={!video || (progress > 0 && progress < 100)}
        >
          Upload and process
        </button>
      </form>
    </div>
  )
}
