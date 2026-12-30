import axios from 'axios'

const AUTH_TOKEN_KEY = 'devmarket_auth_token'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
  timeout: 10000, // 10 second timeout
})

// Attach the Django REST framework token so authenticated endpoints
// (orders, purchases, account actions) can identify the customer.
api.interceptors.request.use((config) => {
  const token = window.localStorage.getItem(AUTH_TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Token ${token}`
  }
  return config
})

// Handle authentication errors globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear invalid token
      window.localStorage.removeItem(AUTH_TOKEN_KEY)
      window.localStorage.removeItem('devmarket_auth_user')
    }
    return Promise.reject(error)
  }
)

export default api
