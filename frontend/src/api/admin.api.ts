import { api } from './axiosInstance'
import type { User, UserRole } from '../types/auth'

export interface SystemConfig {
  confidence_threshold: string
  severity_low_max: string
  severity_medium_max: string
  video_retention_days: number
  hazard_dedup_distance_m: string
  classes: {
    id: number
    code: string
    label_sq: string
    weight: string
    is_active: boolean
  }[]
}

export interface Ticket {
  id: string
  reporter_id: string
  reporter_name: string
  reporter_role: UserRole
  subject: string
  description: string
  status: 'OPEN' | 'IN_REVIEW' | 'RESOLVED'
  has_attachment: boolean
  is_archived: boolean
  created_at: string
}
export interface AuditLog {
  id: string
  user_id: string | null
  action: string
  entity_type: string | null
  entity_id: string | null
  details: Record<string, unknown>
  created_at: string
}
export const adminApi = {
  users: async () =>
    (await api.get<{ items: User[]; total: number }>('/admin/users')).data,
  setUserStatus: async (id: string, status: User['account_status']) =>
    (await api.patch<User>(`/admin/users/${id}/status`, { status })).data,
  setUserRole: async (id: string, role: UserRole) =>
    (await api.patch<User>(`/admin/users/${id}/role`, { role })).data,
  config: async () => (await api.get<SystemConfig>('/admin/config')).data,
  updateConfig: async (payload: object) =>
    (await api.put<SystemConfig>('/admin/config', payload)).data,
  audits: async () =>
    (await api.get<{ items: AuditLog[]; total: number }>('/admin/audit-logs'))
      .data,
  tickets: async () =>
    (await api.get<{ items: Ticket[]; total: number }>('/tickets')).data,
  setTicketStatus: async (id: string, status: Ticket['status']) =>
    (await api.patch<Ticket>(`/tickets/${id}/status`, { status })).data,
  archiveTicket: async (id: string) =>
    (await api.delete<Ticket>(`/tickets/${id}`)).data,
  ticketAttachment: async (id: string) =>
    (await api.get<Blob>(`/tickets/${id}/attachment`, { responseType: 'blob' })).data,
}
