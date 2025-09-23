import axios, { AxiosResponse, AxiosError } from 'axios'
import toast from 'react-hot-toast'

import type {
  ChatRequest,
  ChatResponse,
  Document,
  DocumentListResponse,
  SearchRequest,
  SearchResponse,
  AnalyticsData,
  HealthCheck,
  ChatSession,
  WidgetChatRequest,
  WidgetChatResponse,
  WidgetConfig,
} from '@/types'

// Create axios instance with default config
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:4000',
  timeout: 30000, // 30 seconds
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    // Log request in development
    if (import.meta.env.DEV) {
      console.log(`🚀 ${config.method?.toUpperCase()} ${config.url}`, config.data)
    }

    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response: AxiosResponse) => {
    // Log response in development
    if (import.meta.env.DEV) {
      console.log(`✅ ${response.config.method?.toUpperCase()} ${response.config.url}`, response.data)
    }

    return response
  },
  (error: AxiosError) => {
    // Log error in development
    if (import.meta.env.DEV) {
      console.error(`❌ ${error.config?.method?.toUpperCase()} ${error.config?.url}`, error.response?.data)
    }

    // Handle common errors
    if (error.response?.status === 401) {
      // Unauthorized - redirect to login or clear auth
      localStorage.removeItem('auth_token')
      // Could redirect to login page here
    } else if (error.response?.status && error.response.status >= 500) {
      // Server error
      toast.error('Erreur serveur. Veuillez réessayer plus tard.')
    } else if (error.code === 'ECONNABORTED') {
      // Timeout
      toast.error('Délai d\'attente dépassé. Veuillez réessayer.')
    } else if (!error.response) {
      // Network error
      toast.error('Erreur de connexion. Vérifiez votre connexion internet.')
    }

    return Promise.reject(error)
  }
)

// Chat API
export const chatApi = {
  sendMessage: async (request: ChatRequest): Promise<ChatResponse> => {
    const response = await api.post<ChatResponse>('/api/chat', request)
    return response.data
  },

  getHistory: async (sessionId: string, limit = 50): Promise<any[]> => {
    const response = await api.get(`/api/chat/sessions/${sessionId}/history`, {
      params: { limit }
    })
    return response.data
  },

  getSessionSummary: async (sessionId: string): Promise<ChatSession> => {
    const response = await api.get<ChatSession>(`/api/chat/sessions/${sessionId}/summary`)
    return response.data
  },

  clearSession: async (sessionId: string): Promise<void> => {
    await api.delete(`/api/chat/sessions/${sessionId}`)
  },
}

// Documents API (Updated for ultra-simple backend)
export const documentsApi = {
  upload: async (file: File, keywords?: string): Promise<any> => {
    const formData = new FormData()
    formData.append('file', file)
    // Note: keywords not supported in ultra-simple backend yet

    const response = await api.post('/api/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      timeout: 120000, // 2 minutes for file uploads
    })
    return response.data
  },

  list: async (skip = 0, limit = 100): Promise<any> => {
    const response = await api.get('/api/documents', { params: { skip, limit } })
    return response.data
  },

  get: async (documentId: string): Promise<any> => {
    const response = await api.get(`/api/documents/${documentId}`)
    return response.data
  },

  delete: async (documentId: string): Promise<void> => {
    await api.delete(`/api/documents/${documentId}`)
  },
}

// Admin API (tenants + documents)
export const adminApi = {
  login: async (username: string, password: string): Promise<{ access_token: string; token_type: string; expires_in: number }> => {
    const response = await api.post('/api/admin/auth/login', {
      username_or_email: username,
      password: password,
    })
    return response.data
  },
  listTenants: async (): Promise<import('@/types').AdminTenantListResponse> => {
    const response = await api.get<import('@/types').AdminTenantListResponse>('/api/admin/tenants')
    return response.data
  },
}

export const adminDocumentsApi = {
  upload: async (tenant_id: string, file: File, keywords?: string): Promise<Document> => {
    const formData = new FormData()
    formData.append('tenant_id', tenant_id)
    formData.append('file', file)
    if (keywords) formData.append('keywords', keywords)

    const response = await api.post<Document>('/api/admin/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    })
    return response.data
  },
}


// Tenant Admin API
export const tenantAdminApi = {
  login: async (tenant: string, username: string, password: string): Promise<{ access_token: string; token_type: string; expires_in: number }> => {
    const response = await api.post('/api/tenant/auth/login', {
      tenant_slug_or_id: tenant,
      username_or_email: username,
      password: password,
    })
    return response.data
  },
}

// Tenant-scoped Documents API (for tenant admins)
export const tenantDocumentsApi = {
  upload: async (file: File, keywords?: string): Promise<Document> => {
    const formData = new FormData()
    formData.append('file', file)
    if (keywords) {
      formData.append('keywords', keywords)
    }

    const response = await api.post('/api/tenant/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
    const data = response.data as any
    return {
      id: data.id,
      filename: data.filename,
      file_type: data.file_type,
      file_size: data.file_size,
      upload_date: data.created_at,
      status: data.status,
      chunk_count: data.chunk_count,
    }
  },

  list: async (skip = 0, limit = 100): Promise<DocumentListResponse> => {
    const response = await api.get('/api/tenant/documents', { params: { skip, limit } })
    const data = response.data as any
    const documents = (data.documents || []).map((d: any) => ({
      id: d.id,
      filename: d.filename,
      file_type: d.file_type,
      file_size: d.file_size,
      upload_date: d.created_at,
      status: d.status,
      chunk_count: d.chunk_count,
    }))
    return { documents, total_count: data.total_count || documents.length }
  },
  delete: async (documentId: string): Promise<void> => {
    await api.delete(`/api/tenant/documents/${documentId}`)
  },
}

// Search API
export const searchApi = {
  semantic: async (request: SearchRequest): Promise<SearchResponse> => {
    const response = await api.post<SearchResponse>('/api/search/semantic', request)
    return response.data
  },

  keywords: async (keywords: string[], k = 10, chunkType?: string): Promise<SearchResponse> => {
    const response = await api.post<SearchResponse>('/api/search/keywords', null, {
      params: { keywords: keywords.join(','), k, chunk_type: chunkType }
    })
    return response.data
  },

  hybrid: async (request: {
    query: string
    keywords?: string[]
    k?: number
    semantic_weight?: number
    keyword_weight?: number
  }): Promise<SearchResponse> => {
    const response = await api.post<SearchResponse>('/api/search/hybrid', request)
    return response.data
  },

  getAnalytics: async (days = 30): Promise<AnalyticsData> => {
    const response = await api.get<AnalyticsData>('/api/search/analytics', {
      params: { days }
    })
    return response.data
  },

  getStats: async (): Promise<any> => {
    const response = await api.get('/api/search/stats')
    return response.data
  },
}

// Widget API
export const widgetApi = {
  chat: async (request: WidgetChatRequest): Promise<WidgetChatResponse> => {
    const response = await api.post<WidgetChatResponse>('/widget/chat', request)
    return response.data
  },

  getConfig: async (): Promise<WidgetConfig> => {
    const response = await api.get<WidgetConfig>('/widget/config')
    return response.data
  },

  getHealth: async (): Promise<any> => {
    const response = await api.get('/widget/health')
    return response.data
  },

  getStatus: async (): Promise<any> => {
    const response = await api.get('/widget/status')
    return response.data
  },
}

// Health API
export const healthApi = {
  basic: async (): Promise<HealthCheck> => {
    const response = await api.get<HealthCheck>('/health')
    return response.data
  },

  detailed: async (): Promise<HealthCheck> => {
    const response = await api.get<HealthCheck>('/health/detailed')
    return response.data
  },

  ready: async (): Promise<any> => {
    const response = await api.get('/health/ready')
    return response.data
  },

  live: async (): Promise<any> => {
    const response = await api.get('/health/live')
    return response.data
  },
}

// Utility functions
export const handleApiError = (error: AxiosError): string => {
  const data = error.response?.data as any
  if (data?.detail) {
    return data.detail
  } else if (data?.message) {
    return data.message
  } else if (error.message) {
    return error.message
  } else {
    return 'Une erreur inattendue s\'est produite'
  }
}

export const isApiError = (error: any): error is AxiosError => {
  return error.isAxiosError === true
}

export default api
