const API_BASE = '/api'

function getToken() {
  return window.localStorage.getItem('medibot_token') || ''
}

export function setToken(token) {
  if (token) {
    window.localStorage.setItem('medibot_token', token)
  } else {
    window.localStorage.removeItem('medibot_token')
  }
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  }
  const token = getToken()
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`)
  }
  return data
}

export const api = {
  health: () => request('/health'),
  login: (payload) => request('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  register: (payload) => request('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/auth/me'),
  demoAccounts: () => request('/auth/demo-accounts'),
  getProfile: () => request('/profile'),
  updateProfile: (payload) => request('/profile', { method: 'PUT', body: JSON.stringify(payload) }),

  getChatSessions: () => request('/chat/sessions'),
  createChatSession: (title) =>
    request('/chat/sessions', { method: 'POST', body: JSON.stringify({ title }) }),
  getChatSession: (id) => request(`/chat/sessions/${id}`),
  sendChatMessage: (payload) =>
    request('/chat/message', { method: 'POST', body: JSON.stringify(payload) }),

  getSpecialties: () => request('/specialties'),
  getDoctors: (params = {}) => {
    const search = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '' && v !== 'all') {
        search.set(k, String(v))
      }
    })
    const qs = search.toString()
    return request(`/doctors${qs ? `?${qs}` : ''}`)
  },
  getAppointments: () => request('/appointments'),
  bookAppointment: (payload) =>
    request('/appointments', { method: 'POST', body: JSON.stringify(payload) }),
  updateAppointment: (id, payload) =>
    request(`/appointments/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  getMetrics: (days) => request(`/metrics${days ? `?days=${days}` : ''}`),
  addMetric: (payload) => request('/metrics', { method: 'POST', body: JSON.stringify(payload) }),
  deleteMetric: (id) => request(`/metrics/${id}`, { method: 'DELETE' }),

  getRecords: (type) => request(`/records${type && type !== 'all' ? `?type=${encodeURIComponent(type)}` : ''}`),
  addRecord: (payload) => request('/records', { method: 'POST', body: JSON.stringify(payload) }),
  deleteRecord: (id) => request(`/records/${id}`, { method: 'DELETE' }),
  explainRecord: (id) => request(`/records/${id}/explain`, { method: 'POST' }),

  getInsights: (refresh = false) => request(`/insights${refresh ? '?refresh=1' : ''}`),

  getNotifications: () => request('/notifications'),
  markNotificationRead: (id) => request(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () => request('/notifications/read-all', { method: 'POST' }),
  deleteNotification: (id) => request(`/notifications/${id}`, { method: 'DELETE' }),

  getDoctorDashboard: (doctorId) =>
    request(`/doctor/dashboard${doctorId ? `?doctor_id=${doctorId}` : ''}`),
  doctorUpdateAppointment: (id, payload) =>
    request(`/doctor/appointments/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  doctorUpdateProfile: (payload) =>
    request('/doctor/profile', { method: 'PATCH', body: JSON.stringify(payload) }),
  doctorAddRecord: (payload) =>
    request('/doctor/records', { method: 'POST', body: JSON.stringify(payload) }),

  getAdminOverview: () => request('/admin/overview'),
  getAdminUsers: (params = {}) => {
    const search = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== 'all') search.set(k, String(v))
    })
    const qs = search.toString()
    return request(`/admin/users${qs ? `?${qs}` : ''}`)
  },
  adminUpdateUser: (id, payload) =>
    request(`/admin/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  getAdminDoctors: () => request('/admin/doctors'),
  adminAddDoctor: (payload) =>
    request('/admin/doctors', { method: 'POST', body: JSON.stringify(payload) }),
  adminUpdateDoctor: (id, payload) =>
    request(`/admin/doctors/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  getAdminAppointments: () => request('/admin/appointments'),
  adminBroadcastNotification: (payload) =>
    request('/admin/notifications/broadcast', { method: 'POST', body: JSON.stringify(payload) }),
}
