import { api } from './axiosInstance'
import type { Hazard, Zone } from '../types/hazard'

export interface HazardFilters {
  class?: string
  level?: string
  from?: string
  to?: string
  zone_id?: string
}

export const hazardsApi = {
  list: async (filters: HazardFilters = {}) =>
    (
      await api.get<{ items: Hazard[]; total: number }>('/hazards', {
        params: filters,
      })
    ).data,
  video: async (id: string) =>
    (await api.get<{ items: Hazard[]; total: number }>(`/videos/${id}/hazards`))
      .data,
  videoBlob: async (id: string) =>
    (
      await api.get<Blob>(`/videos/${id}/content`, {
        responseType: 'blob',
        timeout: 0,
      })
    ).data,
  resolve: async (id: string) => api.delete(`/hazards/${id}`),
  zones: async () => (await api.get<Zone[]>('/zones')).data,
  createZone: async (payload: {
    name: string
    type: 'Polygon'
    coordinates: number[][][]
  }) => (await api.post<Zone>('/zones', payload)).data,
  deleteZone: async (id: string) => api.delete(`/zones/${id}`),
  renameZone: async ({ id, name }: { id: string; name: string }) =>
    (await api.patch<Zone>(`/zones/${id}`, { name })).data,
  export: async (format: 'csv' | 'pdf', filters: HazardFilters) =>
    (
      await api.get<Blob>('/reports/export', {
        params: { format, ...filters },
        responseType: 'blob',
        timeout: 0,
      })
    ).data,
}
