import { useEffect } from 'react'
import {
  CircleMarker,
  MapContainer,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
} from 'react-leaflet'

import type { Hazard } from '../../types/hazard'
import { HeatLayer } from './HeatLayer'

const color = { HIGH: '#dc2626', MEDIUM: '#eab308', LOW: '#16a34a' }

function SyncMarker({ hazard }: { hazard: Hazard | null }) {
  const map = useMap()
  useEffect(() => {
    if (hazard?.latitude != null && hazard.longitude != null)
      map.flyTo(
        [hazard.latitude, hazard.longitude],
        Math.max(map.getZoom(), 17),
      )
  }, [hazard, map])
  return hazard?.latitude != null && hazard.longitude != null ? (
    <CircleMarker
      center={[hazard.latitude, hazard.longitude]}
      radius={11}
      pathOptions={{
        color: '#0f172a',
        fillColor: '#2dd4bf',
        fillOpacity: 1,
        weight: 3,
      }}
    >
      <Tooltip permanent direction="top" offset={[0, -12]}>
        Video detection: {hazard.class_label}
      </Tooltip>
    </CircleMarker>
  ) : null
}

export function MapView({
  hazards,
  activeHazard,
  onSelect,
  onWatchVideo,
}: {
  hazards: Hazard[]
  activeHazard: Hazard | null
  onSelect: (hazard: Hazard) => void
  onWatchVideo: (hazard: Hazard) => void
}) {
  return (
    <MapContainer center={[41.3275, 19.8187]} zoom={13} className="hazard-map">
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <HeatLayer hazards={hazards} />
      {hazards
        .filter((item) => item.latitude != null && item.longitude != null)
        .map((hazard) => (
          <CircleMarker
            key={hazard.id}
            center={[hazard.latitude!, hazard.longitude!]}
            radius={7}
            pathOptions={{
              color: color[hazard.severity_level],
              fillColor: color[hazard.severity_level],
              fillOpacity: 0.85,
            }}
            eventHandlers={{ click: () => onSelect(hazard) }}
          >
            <Popup>
              <strong>{hazard.class_label}</strong>
              <br />
              Severity {hazard.severity_score.toFixed(2)}
              <br />
              <button
                className="map-video-action"
                onClick={() => onWatchVideo(hazard)}
              >
                Watch video at {hazard.frame_timestamp_seconds.toFixed(1)} s
              </button>
            </Popup>
          </CircleMarker>
        ))}
      <SyncMarker hazard={activeHazard} />
    </MapContainer>
  )
}
