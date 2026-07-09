export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH'

export interface Hazard {
  id: string
  video_id: string
  frame_timestamp_seconds: number
  class_code: string
  class_label: string
  confidence_score: number
  bbox_x: number
  bbox_y: number
  bbox_width: number
  bbox_height: number
  severity_score: number
  severity_level: SeverityLevel
  latitude: number | null
  longitude: number | null
  zone_id: string | null
  zone_name: string | null
  detected_at: string
  resolved_at: string | null
  resolved_by_user_id: string | null
}

export interface Zone {
  id: string
  name: string
  created_by_user_id: string
  coordinates: number[][][]
  created_at: string
}
