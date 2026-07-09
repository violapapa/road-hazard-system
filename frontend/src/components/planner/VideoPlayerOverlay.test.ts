import { describe, expect, it } from 'vitest'
import {
  hazardsAtTime,
  hazardsDiscoveredByTime,
  hitTestHazard,
} from './overlayGeometry'
import type { Hazard } from '../../types/hazard'

const hazard: Hazard = {
  id: 'hazard-1',
  video_id: 'video-1',
  frame_timestamp_seconds: 2,
  class_code: 'pothole',
  class_label: 'Pothole',
  confidence_score: 0.9,
  bbox_x: 10,
  bbox_y: 20,
  bbox_width: 30,
  bbox_height: 40,
  severity_score: 0.8,
  severity_level: 'HIGH',
  latitude: 41.3,
  longitude: 19.8,
  zone_id: 'zone-1',
  zone_name: 'Central Tirana',
  detected_at: '2026-06-30T00:00:00Z',
  resolved_at: null,
  resolved_by_user_id: null,
}

describe('video overlay synchronization', () => {
  it('selects detections only inside the 350ms sample window', () => {
    expect(hazardsAtTime([hazard], 2.35)).toEqual([hazard])
    expect(hazardsAtTime([hazard], 2.36)).toEqual([])
  })

  it('hit-tests inclusive bounding-box edges', () => {
    expect(hitTestHazard([hazard], 40, 60)).toBe(hazard)
    expect(hitTestHazard([hazard], 41, 60)).toBeUndefined()
  })

  it('keeps a hazard visible from its discovery time through the end', () => {
    expect(hazardsDiscoveredByTime([hazard], 1.99)).toEqual([])
    expect(hazardsDiscoveredByTime([hazard], 2)).toEqual([hazard])
    expect(hazardsDiscoveredByTime([hazard], 200)).toEqual([hazard])
  })

  it('orders discovered hazards by their first appearance', () => {
    const later = { ...hazard, id: 'hazard-2', frame_timestamp_seconds: 5 }
    expect(hazardsDiscoveredByTime([later, hazard], 10)).toEqual([hazard, later])
  })
})
