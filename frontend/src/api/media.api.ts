import { api } from './axiosInstance'
import type { Vehicle, VideoList, VideoUpload } from '../types/media'

export const mediaApi = {
  vehicles: async () => (await api.get<Vehicle[]>('/vehicles/me')).data,
  createVehicle: async (
    payload: Omit<Vehicle, 'id' | 'is_active' | 'created_at'>,
  ) => (await api.post<Vehicle>('/vehicles', payload)).data,
  updateVehicle: async (
    id: string,
    payload: Partial<Omit<Vehicle, 'id' | 'operator_id' | 'created_at'>>,
  ) => (await api.put<Vehicle>(`/vehicles/${id}`, payload)).data,
  videos: async () => (await api.get<VideoList>('/videos/me')).data,
  removeVideo: async (id: string) => api.delete(`/videos/${id}`),
  upload: async (data: FormData, onProgress: (percent: number) => void) =>
    (
      await api.post<VideoUpload & { warning: string | null }>(
        '/videos/upload',
        data,
        {
          timeout: 0,
          onUploadProgress: (event) => {
            if (event.total)
              onProgress(Math.round((event.loaded / event.total) * 100))
          },
        },
      )
    ).data,
}
