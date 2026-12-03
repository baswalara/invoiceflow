import type {
  DashboardSummary,
  PurchaseOrderSummary,
  RunDetail,
  RunListResponse,
  VendorSummary,
} from '../types/api'

const rawBase = import.meta.env.VITE_API_BASE_URL ?? ''
export const API_BASE_URL = rawBase.replace(/\/+$/, '')

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    credentials: 'include',
    headers: {
      ...(init.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...init.headers,
    },
  })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (typeof data?.detail === 'string') msg = data.detail
    } catch {
      // ignore non-JSON error bodies
    }
    throw new ApiError(res.status, msg)
  }
  return res.json() as Promise<T>
}

export const api = {
  me: () => request<{ authenticated: boolean; actor: string }>('/api/v1/auth/me'),
  login: (password: string) =>
    request<{ authenticated: boolean; actor: string }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),
  logout: () => request<{ authenticated: boolean }>('/api/v1/auth/logout', { method: 'POST' }),

  dashboardSummary: () => request<DashboardSummary>('/api/v1/dashboard/summary'),

  uploadInvoice: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<{ run_id: string; processing_status: string; message: string }>('/api/v1/runs', {
      method: 'POST',
      body: form,
    })
  },

  uploadInvoiceWithProgress: (
    file: File,
    onProgress: (percent: number) => void,
  ): Promise<{ run_id: string; processing_status: string; message: string }> => {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest()
      xhr.open('POST', `${API_BASE_URL}/api/v1/runs`)
      xhr.withCredentials = true

      xhr.upload.onprogress = (evt) => {
        if (evt.lengthComputable && evt.total > 0) {
          onProgress(Math.round((evt.loaded / evt.total) * 100))
        }
      }

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText))
          } catch {
            reject(new ApiError(xhr.status, 'Invalid response from server.'))
          }
        } else {
          let msg = `Upload failed (${xhr.status})`
          try {
            const data = JSON.parse(xhr.responseText)
            if (typeof data?.detail === 'string') msg = data.detail
          } catch {
            // ignore
          }
          reject(new ApiError(xhr.status, msg))
        }
      }

      xhr.onerror = () => reject(new ApiError(0, 'Network error while uploading invoice.'))

      const form = new FormData()
      form.append('file', file)
      xhr.send(form)
    })
  },

  getRun: (runId: string) => request<RunDetail>(`/api/v1/runs/${runId}`),

  retryRun: (runId: string) =>
    request<{ run_id: string; processing_status: string; message: string }>(`/api/v1/runs/${runId}/retry`, {
      method: 'POST',
    }),

  listRuns: (params: {
    page?: number
    page_size?: number
    search?: string
    recommendation?: string
    processing_status?: string
    sort?: string
  }) => {
    const qs = new URLSearchParams()
    if (params.page) qs.set('page', String(params.page))
    if (params.page_size) qs.set('page_size', String(params.page_size))
    if (params.search) qs.set('search', params.search)
    if (params.recommendation) qs.set('recommendation', params.recommendation)
    if (params.processing_status) qs.set('processing_status', params.processing_status)
    if (params.sort) qs.set('sort', params.sort)
    return request<RunListResponse>(`/api/v1/runs?${qs.toString()}`)
  },

  reviewRun: (runId: string, action: 'ACCEPTED' | 'REJECTED' | 'OVERRIDDEN', note: string) =>
    request<{
      run_id: string
      recommendation: string
      human_disposition: string
      human_review_note: string | null
    }>(`/api/v1/runs/${runId}/review`, {
      method: 'POST',
      body: JSON.stringify({ action, note }),
    }),

  listPurchaseOrders: () => request<PurchaseOrderSummary[]>('/api/v1/purchase-orders'),
  listVendors: () => request<VendorSummary[]>('/api/v1/vendors'),
}

export function formatMoney(amount: string | null | undefined, currency?: string | null): string {
  if (amount === null || amount === undefined || amount === '') return '—'
  const num = Number(amount)
  if (Number.isNaN(num)) return `${currency ?? ''} ${amount}`.trim()
  const formatted = num.toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
  return currency ? `${currency} ${formatted}` : formatted
}
