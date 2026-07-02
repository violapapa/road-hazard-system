import { useEffect } from 'react'
import L from 'leaflet'
import 'leaflet.heat'
import { useMap } from 'react-leaflet'

import type { Hazard } from '../../types/hazard'

export function HeatLayer({ hazards }: { hazards: Hazard[] }) {
  const map = useMap()
  useEffect(() => {
    const points = hazards
      .filter((item) => item.latitude !== null && item.longitude !== null)
      .map(
        (item) =>
          [
            item.latitude!,
            item.longitude!,
            Math.max(0.2, item.severity_score),
          ] as L.HeatLatLngTuple,
      )
    const layer = L.heatLayer(points, {
      radius: 28,
      blur: 20,
      maxZoom: 18,
      gradient: { 0.2: '#22c55e', 0.55: '#eab308', 0.9: '#ef4444' },
    }).addTo(map)
    return () => {
      map.removeLayer(layer)
    }
  }, [hazards, map])
  return null
}
