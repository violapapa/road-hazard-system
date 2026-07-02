export interface Vehicle {
  id: string
  operator_id?: string
  plate_number: string
  camera_mount_height_m: string
  camera_tilt_angle_deg: string
  camera_horizontal_fov_deg: string
  is_active: boolean
  created_at: string
}

export type VideoStatus =
  | 'PENDING'
  | 'EXTRACTING'
  | 'INFERENCE'
  | 'COMPLETED'
  | 'FAILED'

export interface VideoUpload {
  id: string
  vehicle_id: string | null
  original_filename: string
  file_size_bytes: number
  has_gps: boolean
  current_status: VideoStatus
  uploaded_at: string
}

export interface VideoList {
  items: VideoUpload[]
  total: number
  offset: number
  limit: number
}
