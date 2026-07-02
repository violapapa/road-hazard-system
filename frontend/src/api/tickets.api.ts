import { api } from './axiosInstance'

export interface SupportTicket {
  id: string
  subject: string
  description: string
  status: 'OPEN' | 'IN_REVIEW' | 'RESOLVED'
  has_attachment: boolean
  created_at: string
}

export const ticketsApi = {
  create: async (data: FormData) =>
    (await api.post<SupportTicket>('/tickets', data)).data,
}
