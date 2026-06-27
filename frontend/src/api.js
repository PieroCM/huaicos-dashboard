import axios from 'axios'

// En dev usa el backend en :8000 (CORS habilitado).
// En Docker, el build inyecta VITE_API_BASE=/api y nginx hace proxy /api -> backend:8000.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || 'http://localhost:8000',
  timeout: 45000,
})

export default api
