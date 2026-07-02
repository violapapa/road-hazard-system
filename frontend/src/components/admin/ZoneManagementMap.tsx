import { MapContainer, Polygon, Popup, TileLayer } from 'react-leaflet'

import type { Zone } from '../../types/hazard'
import { DrawZoneControl } from '../planner/DrawZoneControl'

export function ZoneManagementMap({
  zones,
  onCreate,
}: {
  zones: Zone[]
  onCreate: (coordinates: number[][][]) => void
}) {
  return (
    <MapContainer center={[41.3275, 19.8187]} zoom={13} className="zone-admin-map">
      <TileLayer
        attribution="&copy; OpenStreetMap contributors"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {zones.map((zone) => (
        <Polygon
          key={zone.id}
          positions={zone.coordinates[0].map(([longitude, latitude]) => [latitude, longitude])}
          pathOptions={{ color: '#0f766e', fillColor: '#14b8a6', fillOpacity: 0.18 }}
        >
          <Popup><strong>{zone.name}</strong></Popup>
        </Polygon>
      ))}
      <DrawZoneControl onCreate={onCreate} />
    </MapContainer>
  )
}
