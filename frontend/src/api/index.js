import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/* ============ 请求拦截器：自动注入 Authorization ============ */
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

/* ============ 响应拦截器：统一处理 FastAPI 格式错误 & 401 跳转 ============ */
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.code === 'ECONNABORTED') {
      ElMessage.error('请求超时，AI 服务可能繁忙，请稍后重试')
    } else if (error.response) {
      const { status, data } = error.response

      // 登录失败不是会话过期，应显示后端返回的凭证错误。
      if (status === 401) {
        const isLoginRequest = error.config?.url?.includes('/auth/login')
        if (isLoginRequest) {
          ElMessage.error(
            typeof data?.detail === 'string' ? data.detail : '用户名或密码错误',
          )
          return Promise.reject(error)
        }

        // 其他接口 401 → 清除无效 token 并跳回登录页
        localStorage.removeItem('access_token')
        // 避免重复跳转
        if (window.location.pathname !== '/') {
          window.location.href = '/'
        }
        ElMessage.error('登录已过期，请重新登录')
        return Promise.reject(error)
      }

      // FastAPI 验证错误格式：{ detail: [...] }  或  { detail: "..." }
      const detail = data?.detail
      if (detail) {
        if (Array.isArray(detail)) {
          // 取第一条错误的 msg
          const first = detail[0]
          const msg = first?.msg || JSON.stringify(first)
          ElMessage.error(msg)
        } else if (typeof detail === 'string') {
          ElMessage.error(detail)
        }
      } else {
        ElMessage.error(data?.message || `请求失败 (${status})`)
      }
    } else if (error.request) {
      ElMessage.error('网络连接失败，请检查网络后重试')
    } else {
      ElMessage.error(error.message || '未知错误')
    }

    return Promise.reject(error)
  },
)

export default api
