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
  create: (data) => api.post('/appointments/', data),
  setStatus: (id, status) => api.post(`/appointments/${id}/status/`, { status }),
};

export const patientsApi = {
  list: () => api.get('/patients/'),
  remove: (id) => api.delete(`/patients/${id}/`),
};
