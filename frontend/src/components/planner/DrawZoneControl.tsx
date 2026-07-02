import { useEffect } from 'react'
import L from 'leaflet'
import 'leaflet-draw'
import { useMap } from 'react-leaflet'

export function DrawZoneControl({
  onCreate,
}: {
  onCreate: (coordinates: number[][][]) => void
}) {
  const map = useMap()
  useEffect(() => {
    const drawn = new L.FeatureGroup().addTo(map)
    const control = new L.Control.Draw({
      edit: { featureGroup: drawn },
      draw: {
        marker: false,
        circle: false,
        circlemarker: false,
        polyline: false,
        rectangle: false,
      },
    })
    map.addControl(control)
    const created = (event: L.LeafletEvent) => {
      const drawEvent = event as L.DrawEvents.Created
      drawn.addLayer(drawEvent.layer)
      const geometry = drawEvent.layer.toGeoJSON().geometry
      if (geometry.type === 'Polygon') onCreate(geometry.coordinates)
    }
    map.on(L.Draw.Event.CREATED, created)
    return () => {
      map.off(L.Draw.Event.CREATED, created)
      map.removeControl(control)
      map.removeLayer(drawn)
    }
  }, [map, onCreate])
  return null
}
