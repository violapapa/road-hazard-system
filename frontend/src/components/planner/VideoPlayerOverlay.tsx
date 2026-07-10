import { useCallback, useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import { hazardsApi } from '../../api/hazards.api'
import type { Hazard } from '../../types/hazard'
import { hazardsAtTime, hazardsDiscoveredByTime } from './overlayGeometry'

const colors = { HIGH: '#ef4444', MEDIUM: '#facc15', LOW: '#22c55e' }
export function VideoPlayerOverlay({
  videoId,
  hazards,
  seekToSeconds,
  seekRequestId,
  onSelect,
  onActive,
}: {
  videoId: string
  hazards: Hazard[]
  seekToSeconds?: number
  seekRequestId?: number
  onSelect: (hazard: Hazard) => void
  onActive: (hazard: Hazard | null) => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const visible = useRef<Hazard[]>([])
  const [source, setSource] = useState<string | null>(null)
  const [visibleHazards, setVisibleHazards] = useState<Hazard[]>([])
  const [linkedHazardId, setLinkedHazardId] = useState<string | null>(null)
  const blob = useQuery({
    queryKey: ['video-content', videoId],
    queryFn: () => hazardsApi.videoBlob(videoId),
  })

  useEffect(() => {
    if (!blob.data) return
    const url = URL.createObjectURL(blob.data)
    setSource(url)
    return () => {
      URL.revokeObjectURL(url)
      setSource(null)
    }
  }, [blob.data])

  const draw = useCallback(() => {
    const player = video.current
    const overlay = canvas.current
    if (!player || !overlay) return
    overlay.width = player.videoWidth || 1280
    overlay.height = player.videoHeight || 720
    const context = overlay.getContext('2d')
    if (!context) return
    context.clearRect(0, 0, overlay.width, overlay.height)
    const currentlyVisible = hazardsAtTime(hazards, player.currentTime)
    const discovered = hazardsDiscoveredByTime(hazards, player.currentTime)
    const orderedHazards = hazardsDiscoveredByTime(hazards, Number.POSITIVE_INFINITY)
    visible.current = currentlyVisible
    currentlyVisible.forEach((hazard) => {
      context.strokeStyle = colors[hazard.severity_level]
      context.fillStyle = colors[hazard.severity_level]
      context.lineWidth = 4
      context.strokeRect(
        hazard.bbox_x,
        hazard.bbox_y,
        hazard.bbox_width,
        hazard.bbox_height,
      )
      context.font = 'bold 18px sans-serif'
      const listIndex = orderedHazards.findIndex((item) => item.id === hazard.id)
      const label = `#${listIndex + 1} ${hazard.class_label} ${(hazard.confidence_score * 100).toFixed(0)}%`
      const width = context.measureText(label).width + 12
      context.fillRect(
        hazard.bbox_x,
        Math.max(0, hazard.bbox_y - 25),
        width,
        25,
      )
      context.fillStyle = '#0f172a'
      context.fillText(
        label,
        hazard.bbox_x + 6,
        Math.max(18, hazard.bbox_y - 6),
      )
    })
    setVisibleHazards(discovered)
    const linked = discovered.find((item) => item.id === linkedHazardId)
    const latestGeolocated = [...currentlyVisible]
      .reverse()
      .find((item) => item.latitude != null)
    onActive(linked ?? latestGeolocated ?? null)
  }, [hazards, linkedHazardId, onActive])

  useEffect(() => {
    const player = video.current
    if (!player || seekToSeconds == null || !Number.isFinite(seekToSeconds)) return
    const seek = () => {
      player.currentTime = Math.min(Math.max(0, seekToSeconds), player.duration || seekToSeconds)
      draw()
    }
    if (player.readyState >= HTMLMediaElement.HAVE_METADATA) seek()
    else player.addEventListener('loadedmetadata', seek, { once: true })
    return () => player.removeEventListener('loadedmetadata', seek)
  }, [draw, seekToSeconds, seekRequestId, source])

  if (blob.isLoading || !source)
    return <div className="video-placeholder">Loading protected video...</div>
  if (blob.isError)
    return <div className="alert error">Video content is unavailable.</div>
  return (
    <div className="video-review-player">
      <div className="video-overlay">
        <video
          ref={video}
          src={source}
          controls
          onLoadedMetadata={draw}
          onTimeUpdate={draw}
          onSeeked={draw}
        />
        <canvas ref={canvas} aria-hidden="true" />
      </div>
      <div className="video-map-links" aria-live="polite">
        <div>
          <strong>Hazards discovered in this video</strong>
          <small>Each hazard remains here after it first appears. Select one to locate its marker.</small>
        </div>
        {visibleHazards.length ? (
          <div className="video-map-link-list">
            {visibleHazards.map((hazard, index) => {
              const geolocated = hazard.latitude != null && hazard.longitude != null
              return (
                <button
                  key={hazard.id}
                  className={`video-map-link ${linkedHazardId === hazard.id ? 'active' : ''}`}
                  disabled={!geolocated}
                  onClick={() => {
                    setLinkedHazardId(hazard.id)
                    onSelect(hazard)
                    onActive(hazard)
                  }}
                >
                  <span style={{ background: colors[hazard.severity_level] }}>#{index + 1}</span>
                  <strong>{hazard.class_label}</strong>
                  <small>
                    {hazard.frame_timestamp_seconds.toFixed(1)} s · {geolocated ? 'Show on map' : 'No GPS position'}
                  </small>
                </button>
              )
            })}
          </div>
        ) : <p className="muted">No hazards discovered yet. Continue playback.</p>}
      </div>
    </div>
  )
}
