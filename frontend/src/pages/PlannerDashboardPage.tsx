import { useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { hazardsApi } from '../api/hazards.api'
import { MapView } from '../components/planner/MapView'
import { VideoPlayerOverlay } from '../components/planner/VideoPlayerOverlay'
import type { Hazard } from '../types/hazard'

export function PlannerDashboardPage() {
  const queryClient = useQueryClient()
  const hazards = useQuery({
    queryKey: ['hazards'],
    queryFn: () => hazardsApi.list(),
  })
  const [videoId, setVideoId] = useState('')
  const [selected, setSelected] = useState<Hazard | null>(null)
  const [active, setActive] = useState<Hazard | null>(null)
  const [videoSeek, setVideoSeek] = useState<{
    videoId: string
    seconds: number
    requestId: number
  } | null>(null)
  const videoSection = useRef<HTMLElement>(null)
  const videoHazards = useQuery({
    queryKey: ['video-hazards', videoId],
    queryFn: () => hazardsApi.video(videoId),
    enabled: Boolean(videoId),
  })
  const zones = useQuery({ queryKey: ['zones'], queryFn: hazardsApi.zones })
  const resolveHazard = useMutation({
    mutationFn: hazardsApi.resolve,
    onSuccess: async () => {
      setSelected(null)
      setActive(null)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['hazards'] }),
        queryClient.invalidateQueries({ queryKey: ['video-hazards'] }),
      ])
    },
  })
  const videos = useMemo(
    () => [...new Set(hazards.data?.items.map((item) => item.video_id) ?? [])],
    [hazards.data],
  )
  function watchHazardVideo(hazard: Hazard) {
    setSelected(hazard)
    setActive(hazard)
    setVideoId(hazard.video_id)
    setVideoSeek({
      videoId: hazard.video_id,
      seconds: hazard.frame_timestamp_seconds,
      requestId: Date.now(),
    })
    window.setTimeout(
      () => videoSection.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }),
      0,
    )
  }
  return (
    <div className="planner-dashboard">
      <div className="page-heading">
        <div>
          <span className="eyebrow">SD-03 · Spatial review</span>
          <h1>Planner risk dashboard</h1>
          <p>
            Inspect hazard density, review synchronized detections, and use
            administrator-defined zones in reports.
          </p>
        </div>
        <span className="status-pill">
          {hazards.data?.total ?? 0} detections
        </span>
      </div>
      <div className="planner-grid">
        <section className="panel map-panel">
          <MapView
            hazards={hazards.data?.items ?? []}
            activeHazard={active}
            onSelect={setSelected}
            onWatchVideo={watchHazardVideo}
          />
        </section>
        <aside className="panel detail-panel">
          <h2>Detection details</h2>
          {selected ? (
            <dl>
              <dt>Class</dt>
              <dd>{selected.class_label}</dd>
              <dt>Severity</dt>
              <dd>
                <span
                  className={`status-pill ${selected.severity_level.toLowerCase()}`}
                >
                  {selected.severity_level}
                </span>{' '}
                {selected.severity_score.toFixed(3)}
              </dd>
              <dt>Confidence</dt>
              <dd>{(selected.confidence_score * 100).toFixed(1)}%</dd>
              <dt>Video time</dt>
              <dd>{selected.frame_timestamp_seconds.toFixed(2)} seconds</dd>
              <dt>Position</dt>
              <dd>
                {selected.latitude == null
                  ? 'No GPS telemetry'
                  : `${selected.latitude.toFixed(6)}, ${selected.longitude!.toFixed(6)}`}
              </dd>
              <dt>Zone</dt>
              <dd>{selected.zone_name ?? 'Outside defined zones'}</dd>
              <dt>Maintenance</dt>
              <dd>
                <button
                  className="button danger-text"
                  disabled={resolveHazard.isPending}
                  onClick={() => {
                    if (window.confirm('Mark this hazard as resolved and remove it from the active map?'))
                      resolveHazard.mutate(selected.id)
                  }}
                >
                  Mark as resolved
                </button>
              </dd>
            </dl>
          ) : (
            <p className="muted">
              Select a map marker or a video bounding box.
            </p>
          )}
        </aside>
      </div>
      <details className="panel zone-management">
        <summary className="zone-management-summary">
          <div>
            <h2>Saved planning zones</h2>
            <p className="muted">Read-only categories maintained by the administrator.</p>
          </div>
          <span className="status-pill">{zones.data?.length ?? 0} zones</span>
        </summary>
        {zones.data?.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Name</th><th>Created</th></tr>
              </thead>
              <tbody>
                {zones.data.map((zone) => {
                  return (
                    <tr key={zone.id}>
                      <td><strong>{zone.name}</strong></td>
                      <td>{new Date(zone.created_at).toLocaleString()}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        ) : <p className="muted">No planning zones have been saved.</p>}
      </details>
      <section className="panel video-review" ref={videoSection}>
        <div className="review-toolbar">
          <div>
            <h2>Video and canvas review</h2>
            <p className="muted">
              Detected hazards remain visible from their first appearance to
              the end of the video.
            </p>
          </div>
          <label>
            Processed video
            <select
              value={videoId}
              onChange={(event) => {
                setVideoId(event.target.value)
                setVideoSeek(null)
              }}
            >
              <option value="">Choose a video</option>
              {videos.map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
            </select>
          </label>
        </div>
        {videoId ? (
          <VideoPlayerOverlay
            videoId={videoId}
            hazards={videoHazards.data?.items ?? []}
            seekToSeconds={videoSeek?.videoId === videoId ? videoSeek.seconds : undefined}
            seekRequestId={videoSeek?.videoId === videoId ? videoSeek.requestId : undefined}
            onSelect={(hazard) => {
              setSelected(hazard)
              setActive(hazard)
            }}
            onActive={setActive}
          />
        ) : (
          <div className="video-placeholder">
            Select a processed video to begin synchronized review.
          </div>
        )}
      </section>
    </div>
  )
}
