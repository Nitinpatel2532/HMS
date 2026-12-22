import api from './client';

export const authApi = {
  register: (data) => api.post('/auth/register/', data),
  login: (email, password) => api.post('/auth/login/', { email, password }),
  verifyOtp: (email, otp) => api.post('/auth/verify-otp/', { email, otp }),
  logout: (refresh) => api.post('/auth/logout/', { refresh }),
  me: () => api.get('/auth/me/'),
  updateMe: (data) => api.patch('/auth/me/', data),
  forgotPassword: (email) => api.post('/auth/password/forgot/', { email }),
  resetPassword: (data) => api.post('/auth/password/reset/', data),
};

export const departmentsApi = {
  list: () => api.get('/departments/'),
  create: (data) => api.post('/departments/', data),
  update: (id, data) => api.patch(`/departments/${id}/`, data),
  remove: (id) => api.delete(`/departments/${id}/`),
};

export const doctorsApi = {
  list: (params) => api.get('/doctors/', { params }),
  listAll: () => api.get('/doctors/', { params: { include_inactive: 1 } }),
  create: (data) => api.post('/doctors/', data),
  update: (id, data) => api.patch(`/doctors/${id}/`, data),
  me: () => api.get('/doctors/me/'),
  saveSchedule: (id, data) => api.put(`/doctors/${id}/schedule/`, data),
  slots: (id, date) => api.get(`/doctors/${id}/slots/`, { params: { date } }),
};

export const appointmentsApi = {
  list: (params) => api.get('/appointments/', { params }),
  get: (id) => api.get(`/appointments/${id}/`),
  create: (data) => api.post('/appointments/', data),
  setStatus: (id, status) => api.post(`/appointments/${id}/status/`, { status }),
};

export const consultationsApi = {
  get: (appointmentId) => api.get(`/appointments/${appointmentId}/consultation/`),
  save: (appointmentId, data) => api.put(`/appointments/${appointmentId}/consultation/`, data),
  history: (appointmentId) => api.get(`/appointments/${appointmentId}/history/`),
  prescriptionPdf: (appointmentId) =>
    api.get(`/appointments/${appointmentId}/prescription/`, { responseType: 'blob' }),
};

export const patientsApi = {
  list: () => api.get('/patients/'),
  create: (data) => api.post('/patients/', data),
  remove: (id) => api.delete(`/patients/${id}/`),
};
