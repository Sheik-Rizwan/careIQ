/**
 * Axios API client with JWT interceptors and token refresh.
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../store/authStore';

const API_BASE = import.meta.env.VITE_API_URL || '/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
  withCredentials: true,
});

// Request interceptor — attach JWT
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = useAuthStore.getState().accessToken;
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor — handle 401 and token refresh
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        const refreshToken = useAuthStore.getState().refreshToken;
        if (!refreshToken) throw new Error('No refresh token');
        
        const { data } = await axios.post(`${API_BASE}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        
        useAuthStore.getState().setAccessToken(data.access_token);
        
        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
        }
        return api(originalRequest);
      } catch {
        useAuthStore.getState().logout();
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export default api;

// ── Auth API ────────────────────────────────────────────
export const authApi = {
  register: (data: {
    care_home_name: string;
    admin_first_name: string;
    admin_last_name: string;
    email: string;
    password: string;
  }) => api.post('/auth/register', data),

  login: (data: { email: string; password: string }) =>
    api.post('/auth/login', data),

  logout: () => api.post('/auth/logout'),

  invite: (data: { email: string; first_name?: string; last_name?: string }) =>
    api.post('/auth/invite', data),

  acceptInvite: (data: {
    invite_token: string;
    first_name: string;
    last_name: string;
    password: string;
  }) => api.post('/auth/accept-invite', data),
};

// ── Residents API ───────────────────────────────────────
export const residentsApi = {
  list: (params?: { search?: string; status?: string; page?: number; page_size?: number }) =>
    api.get('/residents', { params }),

  get: (id: string) => api.get(`/residents/${id}`),

  create: (data: any) => api.post('/residents', data),

  update: (id: string, data: any) => api.patch(`/residents/${id}`, data),

  delete: (id: string) => api.delete(`/residents/${id}`),

  getDashboard: (id: string) => api.get(`/residents/${id}/dashboard`),

  updateMedical: (id: string, data: any) => api.put(`/residents/${id}/medical`, data),

  updatePreferences: (id: string, data: any) => api.put(`/residents/${id}/preferences`, data),

  updateMeals: (id: string, data: any) => api.put(`/residents/${id}/meals`, data),

  updateMedications: (id: string, data: any) => api.put(`/residents/${id}/medications`, data),

  updateLifestyle: (id: string, data: any) => api.put(`/residents/${id}/lifestyle`, data),

  getNotes: (id: string) => api.get(`/residents/${id}/notes`),

  addNote: (id: string, data: { note_text: string; voice_transcript?: string; is_critical?: boolean }) =>
    api.post(`/residents/${id}/notes`, data),
};

// ── AI API ──────────────────────────────────────────────
export const aiApi = {
  chat: (residentId: string, data: { message: string; conversation_history?: any[]; stream?: boolean }) =>
    api.post(`/residents/${residentId}/ai/chat`, data),

  adminChat: (data: {
    message: string;
    resident_id?: string;
    query_type?: string;
    conversation_history?: any[];
  }) => api.post('/ai/admin/chat', data),

  feedback: (residentId: string, data: { feedback: string }) =>
    api.post(`/residents/${residentId}/ai/feedback`, data),

  reindex: (residentId: string) => api.post(`/residents/${residentId}/ai/reindex`),
};

// ── Voice API ───────────────────────────────────────────
export const voiceApi = {
  transcribe: (audioBlob: Blob, language?: string) => {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.wav');
    if (language) formData.append('language', language);
    return api.post('/voice/transcribe', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

// ── Tracking API ────────────────────────────────────────
export const trackingApi = {
  getLive: () => api.get('/tracking/live'),
  getCaregiver: (id: string, params?: any) => api.get(`/tracking/caregiver/${id}`, { params }),
  getReport: (params?: any) => api.get('/tracking/report', { params }),
  getReportCSV: (params?: any) => api.get('/tracking/report', {
    params: { ...params, format: 'csv' },
    responseType: 'blob',
  }),
};

// ── Audit API ───────────────────────────────────────────
export const auditApi = {
  list: (params?: any) => api.get('/audit', { params }),
};

// ── Backups API ─────────────────────────────────────────
export const backupsApi = {
  list: () => api.get('/backups'),
  trigger: () => api.post('/backups/trigger'),
  download: (id: string) => api.get(`/backups/${id}/download`, { responseType: 'blob' }),
};

// ── ML API ──────────────────────────────────────────────
export const mlApi = {
  getAnomalies: (params?: any) => api.get('/ml/anomalies', { params }),
  getCoverage: (params?: any) => api.get('/ml/coverage', { params }),
};
