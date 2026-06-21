import api from './index'

const AI_REQUEST_TIMEOUT_MS = 130_000

export function getDashboard(days = 7) {
  return api.get('/dashboard', { params: { days } })
}

export function generateDashboardInsight(days = 7, force = false) {
  return api.post(
    '/dashboard/insights',
    null,
    {
      params: { days, force },
      timeout: AI_REQUEST_TIMEOUT_MS,
    },
  )
}
