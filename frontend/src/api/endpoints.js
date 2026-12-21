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

export const appointmentsApi = {
  list: () => api.get('/appointments/'),
  create: (data) => api.post('/appointments/', data),
  options: () => api.get('/appointments/options/'),
};

export const patientsApi = {
  list: () => api.get('/patients/'),
  remove: (id) => api.delete(`/patients/${id}/`),
};
