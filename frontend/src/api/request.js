import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import router from '@/router'

const service = axios.create({
  baseURL: '/api',
  timeout: 10000
})

service.interceptors.request.use(
  (config) => {
    const auth = useAuthStore()
    if (auth.token) {
      config.headers.Authorization = `Bearer ${auth.token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

service.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const auth = useAuthStore()
      const role = auth.role
      auth.logout()
      router.push(role === 'student' ? '/student-login' : '/login')
      ElMessage.error('认证已过期，请重新登录')
    } else {
      ElMessage.error(error.response?.data?.error || '服务器请求异常')
    }
    return Promise.reject(error)
  }
)

export default service
